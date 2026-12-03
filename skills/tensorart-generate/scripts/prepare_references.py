#!/usr/bin/env python3
"""依照命令行的素材顺序上传 H3 参考图片，输出可以直接作为 ARRAY 值的 JSON。"""

import argparse
import json
import uuid
from pathlib import Path

from upload_file import upload_file


def image_type(path):
    """从文件头识别支持的格式，避免文件扩展名与实际 MIME 不符。"""
    with path.open("rb") as handle:
        header = handle.read(16)
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp", "image/webp"
    raise ValueError(f"不支持的参考图片格式：{path.name}")


def prepare(paths):
    """先验证全部素材，再按原序逐项上传；同名素材也使用不同的对象名。"""
    if not 1 <= len(paths) <= 9:
        raise ValueError("H3 参考生视频需要 1 至 9 张图片")
    files = [(path, *image_type(path)) for path in paths]
    result = []
    for path, suffix, mime in files:
        uploaded = upload_file(path, f"{uuid.uuid4().hex}.{suffix}")
        url = uploaded.get("displayUrl") or uploaded.get("accessUrl")
        if not url:
            raise ValueError(f"上传未返回参考图片地址：{path.name}")
        result.append({"url": url, "mimeType": mime})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+")
    try:
        print(json.dumps(prepare(parser.parse_args().images), ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
