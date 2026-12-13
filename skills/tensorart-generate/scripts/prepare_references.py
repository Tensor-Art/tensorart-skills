#!/usr/bin/env python3
"""校验并上传参考素材（MiniMax-H3 多模态/首尾帧，或图像编辑 1–10 张有序图片），输出可直接用于询价与建单的 JSON。"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from upload_file import upload_file

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024
MAX_AUDIO_BYTES = 20 * 1024 * 1024
MIN_MEDIA_SECONDS = 2.0
MAX_MEDIA_SECONDS = 15.0

MP4_BRANDS = {
    b"isom", b"iso2", b"iso3", b"iso4", b"iso5", b"iso6",
    b"mp41", b"mp42", b"M4V ", b"M4A ", b"avc1", b"hev1",
    b"hvc1", b"dash", b"mp71", b"MSNV",
}


def detect_media_type(path: Path) -> tuple[str, str, str]:
    """根据文件头魔数识别图片/视频/音频真实格式，返回 (扩展名, mimeType, 分类)。"""
    with path.open("rb") as handle:
        header = handle.read(64)
    if not header:
        raise ValueError(f"文件为空：{path.name}")

    # 图片：PNG / JPEG / WEBP
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png", "image"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg", "image"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp", "image/webp", "image"

    # 视频：ISO BMFF ftyp 盒区分 MOV (qt  ) 与 MP4
    if len(header) >= 12 and header[4:8] == b"ftyp":
        major_brand = header[8:12]
        if major_brand == b"qt  ":
            return "mov", "video/quicktime", "video"
        compat_brands = {header[i:i + 4] for i in range(16, len(header) - 3, 4)}
        if major_brand in MP4_BRANDS or bool(compat_brands & MP4_BRANDS):
            return "mp4", "video/mp4", "video"
        if b"qt  " in compat_brands:
            return "mov", "video/quicktime", "video"

    # 音频：WAV / MP3
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "wav", "audio/wav", "audio"
    if header.startswith(b"ID3") or (
        len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0 and (header[1] & 0x06) != 0x00
    ):
        return "mp3", "audio/mpeg", "audio"

    raise ValueError(
        f"不支持的素材格式：{path.name}（仅支持图片 png/jpg/webp、视频 mp4/mov、音频 mp3/wav）"
    )


def image_type(path: Path) -> tuple[str, str]:
    """兼容旧调用：校验并返回图片扩展名与 MIME。"""
    suffix, mime, kind = detect_media_type(path)
    if kind != "image":
        raise ValueError(f"仅支持图片格式（png/jpg/webp）：{path.name}")
    return suffix, mime


def probe_duration_seconds(path: Path) -> float | None:
    """本机存在 ffprobe 时返回音视频真实秒数；不可用时返回 None 交由服务端探测。"""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.check_output(
            [
                ffprobe, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path),
            ],
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        duration = float(out.decode().strip())
        if duration > 0:
            return duration
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None


def _validate_size(path: Path, kind: str) -> None:
    size = path.stat().st_size
    if size <= 0:
        raise ValueError(f"文件为空：{path.name}")
    limit = MAX_VIDEO_BYTES if kind == "video" else (MAX_AUDIO_BYTES if kind == "audio" else MAX_IMAGE_BYTES)
    if size > limit:
        limit_mb = limit // (1024 * 1024)
        raise ValueError(f"{path.name} 体积 {size / (1024 * 1024):.1f}MB 超过上限 {limit_mb}MB")


def prepare(
    paths: list[Path],
    resolution: str | None = None,
    probe_fn=probe_duration_seconds,
    upload_fn=upload_file,
) -> list[dict[str, str]]:
    """先验证全部 H3 参考素材（格式、体积、数量、1080p 组合与可选本地时长），再按原序逐项上传。"""
    if not paths:
        raise ValueError("H3 参考生视频至少需要 1 份图片或视频参考素材")
    if len(paths) > 12:
        raise ValueError(f"H3 参考生视频最多支持 12 份素材，当前传入 {len(paths)} 份")

    inspected: list[tuple[Path, str, str, str]] = []
    counts = {"image": 0, "video": 0, "audio": 0}
    total_video_sec = 0.0
    total_audio_sec = 0.0

    for path in paths:
        suffix, mime, kind = detect_media_type(path)
        _validate_size(path, kind)
        counts[kind] += 1
        if kind in ("video", "audio") and probe_fn is not None:
            dur = probe_fn(path)
            if dur is not None:
                if dur < MIN_MEDIA_SECONDS or dur > MAX_MEDIA_SECONDS:
                    raise ValueError(
                        f"{path.name} 时长约 {dur:.2f} 秒，须在 2–15 秒范围内（请先裁剪后再上传）"
                    )
                if kind == "video":
                    total_video_sec += dur
                else:
                    total_audio_sec += dur
        inspected.append((path, suffix, mime, kind))

    if counts["image"] + counts["video"] == 0:
        raise ValueError("H3 参考生视频至少需要 1 张图片或 1 段视频，不能只传音频")
    if counts["image"] > 9 or counts["video"] > 3 or counts["audio"] > 3:
        raise ValueError(
            f"素材数量超限：最多 9 图、3 视频、3 音频（当前 {counts['image']} 图、{counts['video']} 视频、{counts['audio']} 音频）"
        )
    if total_video_sec > MAX_MEDIA_SECONDS:
        raise ValueError(f"参考视频总时长 {total_video_sec:.2f} 秒超过 15 秒上限，请先裁剪")
    if total_audio_sec > MAX_MEDIA_SECONDS:
        raise ValueError(f"参考音频总时长 {total_audio_sec:.2f} 秒超过 15 秒上限，请先裁剪")

    if resolution and resolution.strip().lower() == "1080p" and counts["video"] > 0:
        if counts["video"] != 1 or counts["image"] > 1 or counts["audio"] != 0:
            raise ValueError(
                f"1080p 模式含参考视频时仅支持 1 段视频 + 最多 1 张图片，且不支持参考音频（当前 {counts['image']} 图、{counts['video']} 视频、{counts['audio']} 音频）"
            )

    result: list[dict[str, str]] = []
    for path, suffix, mime, _ in inspected:
        uploaded = upload_fn(path, f"{uuid.uuid4().hex}.{suffix}", content_type=mime)
        url = uploaded.get("displayUrl") or uploaded.get("accessUrl")
        if not url:
            raise ValueError(f"上传未返回素材地址：{path.name}")
        result.append({"url": url, "mimeType": mime})
    return result


def prepare_frames(
    first_frame: Path | None = None,
    last_frame: Path | None = None,
    upload_fn=upload_file,
) -> dict[str, dict[str, str]]:
    """校验并上传 image2video_minimax_h3 的首帧和/或尾帧图片，返回 {firstFrame?, lastFrame?} 对象。"""
    if first_frame is None and last_frame is None:
        raise ValueError("请至少提供 --first-frame 或 --last-frame 之一")

    checked: list[tuple[str, Path, str, str]] = []
    for key, path in (("firstFrame", first_frame), ("lastFrame", last_frame)):
        if path is None:
            continue
        suffix, mime, kind = detect_media_type(path)
        if kind != "image":
            raise ValueError(f"{key} 仅支持图片（png/jpg/webp）：{path.name}")
        _validate_size(path, kind)
        checked.append((key, path, suffix, mime))

    result: dict[str, dict[str, str]] = {}
    for key, path, suffix, mime in checked:
        uploaded = upload_fn(path, f"{uuid.uuid4().hex}.{suffix}", content_type=mime)
        url = uploaded.get("displayUrl") or uploaded.get("accessUrl")
        if not url:
            raise ValueError(f"上传未返回 {key} 图片地址：{path.name}")
        result[key] = {"url": url, "mimeType": mime}
    return result


def prepare_images_only(
    paths: list[Path],
    upload_fn=upload_file,
) -> list[dict[str, str]]:
    """校验并按原序上传 1–10 张纯图片参考（用于 image_edit_qwen_image_21 等图像编辑工具）。"""
    if not paths:
        raise ValueError("图像编辑至少需要传入 1 张本地图片")
    if len(paths) > 10:
        raise ValueError(f"图像编辑最多支持 10 张图片，当前传入 {len(paths)} 张")

    checked: list[tuple[Path, str, str]] = []
    for path in paths:
        suffix, mime, kind = detect_media_type(path)
        if kind != "image":
            raise ValueError(f"--images-only 仅支持图片格式（png/jpg/webp）：{path.name}")
        _validate_size(path, kind)
        checked.append((path, suffix, mime))

    result: list[dict[str, str]] = []
    for path, suffix, mime in checked:
        uploaded = upload_fn(path, f"{uuid.uuid4().hex}.{suffix}", content_type=mime)
        url = uploaded.get("displayUrl") or uploaded.get("accessUrl")
        if not url:
            raise ValueError(f"上传未返回图片地址：{path.name}")
        result.append({"url": url, "mimeType": mime})
    return result


def prepare_single_image(
    path: Path,
    upload_fn=upload_file,
) -> dict[str, str]:
    """校验并上传单张图片（用于 community_img2img），直接返回 {url, mimeType} 对象。"""
    suffix, mime, kind = detect_media_type(path)
    if kind != "image":
        raise ValueError(f"--single-image 仅支持图片格式（png/jpg/webp）：{path.name}")
    _validate_size(path, kind)
    uploaded = upload_fn(path, f"{uuid.uuid4().hex}.{suffix}", content_type=mime)
    url = uploaded.get("displayUrl") or uploaded.get("accessUrl")
    if not url:
        raise ValueError(f"上传未返回图片地址：{path.name}")
    return {"url": url, "mimeType": mime}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path, nargs="*", help="按顺序上传的参考图/视频/音频文件路径")
    parser.add_argument("--resolution", choices=["480p", "768p", "1080p"], help="可选：提前按目标清晰度检查 H3 素材组合限制")
    parser.add_argument("--first-frame", type=Path, help="IMG2VIDEO 首帧图片路径")
    parser.add_argument("--last-frame", type=Path, help="IMG2VIDEO 尾帧图片路径")
    parser.add_argument("--images-only", action="store_true", help="纯图片编辑模式：校验并按序上传 1–10 张图片（png/jpg/webp <= 20MB）")
    parser.add_argument("--single-image", action="store_true", help="单图图生图模式：校验并上传 1 张图片（png/jpg/webp <= 20MB），输出 {url, mimeType} 对象")
    args = parser.parse_args(argv)

    try:
        if args.single_image:
            if args.images_only or args.first_frame is not None or args.last_frame is not None or args.resolution is not None:
                raise ValueError("--single-image 不能与 --images-only、--first-frame、--last-frame 或 --resolution 同时使用")
            if len(args.media) != 1:
                raise ValueError(f"--single-image 须且仅须传入 1 张本地图片，当前传入 {len(args.media)} 份")
            output = prepare_single_image(args.media[0])
        elif args.images_only:
            if args.first_frame is not None or args.last_frame is not None or args.resolution is not None:
                raise ValueError("--images-only 不能与 --first-frame、--last-frame 或 --resolution 同时使用")
            output = prepare_images_only(args.media)
        elif args.first_frame is not None or args.last_frame is not None:
            if args.media:
                raise ValueError("不能同时传入位置参考素材与 --first-frame/--last-frame")
            output = prepare_frames(args.first_frame, args.last_frame)
        else:
            output = prepare(args.media, resolution=args.resolution)
        print(json.dumps(output, ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
