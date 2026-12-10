#!/usr/bin/env python3
"""上传本地文件到站点对应的对象存储（OSS / Cloudflare R2）。
用法: python3 upload_file.py <本地文件路径> [文件名]
输出: JSON {"displayUrl": "...", "accessUrl": "..."}
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post, get_access_key

# 与 OpenWorks upload.go:inferContentType 保持完全一致，避免不同操作系统 mime.types 差异导致 PUT 403。
EXTENSION_MIME_MAP = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
}


def content_type_for_filename(filename: str) -> str:
    """按文件名扩展名返回与服务端预签名一致的 Content-Type。"""
    ext = Path(filename).suffix.lower()
    if ext in EXTENSION_MIME_MAP:
        return EXTENSION_MIME_MAP[ext]
    return mimetypes.guess_type(filename)[0] or "application/octet-stream"


def upload_file(file_path: str | Path, filename: str, content_type: str | None = None) -> dict:
    """将一个本地文件上传到按站点分配的存储，返回可用于生成的素材地址。"""
    with open(file_path, "rb") as f:
        data = f.read()

    print(f"文件大小: {len(data)} bytes", file=sys.stderr)

    # 1. 获取预签名上传地址
    access_key = get_access_key()
    resp = api_post("file/upload", {"filename": filename}, access_key)
    if str(resp.get("code")) != "0":
        print(f"获取上传地址失败: {json.dumps(resp, ensure_ascii=False)}", file=sys.stderr)
        sys.exit(1)

    upload_url = resp["data"]["uploadUrl"]
    # 上海开发环境有时返回 HTTP 的同主机签名地址，只经 HTTPS 上传。
    if upload_url.startswith("http://"):
        upload_url = "https://" + upload_url[len("http://"):]
    if not upload_url.startswith("https://"):
        sys.exit("上传地址必须使用 HTTPS")
    display_url = resp["data"].get("displayUrl", "")
    access_url = resp["data"].get("accessUrl", "")

    # 2. PUT 上传到对象存储（Content-Type 必须与预签名计算值一致）
    resolved_ct = content_type or content_type_for_filename(filename)
    req = Request(upload_url, data=data, method="PUT", headers={"Content-Type": resolved_ct})
    try:
        with urlopen(req) as r:
            if r.status == 200:
                print("上传成功", file=sys.stderr)
            else:
                print(f"上传失败: HTTP {r.status}", file=sys.stderr)
                sys.exit(1)
    except HTTPError as e:
        print(f"上传失败: HTTP {e.code} {e.reason}", file=sys.stderr)
        sys.exit(1)
    except URLError as e:
        print(f"连接失败: {e.reason}", file=sys.stderr)
        sys.exit(1)

    return {"displayUrl": display_url, "accessUrl": access_url}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("用法: upload_file.py <本地文件路径> [文件名]")
    name = sys.argv[2] if len(sys.argv) == 3 else Path(sys.argv[1]).name
    print(json.dumps(upload_file(sys.argv[1], name), ensure_ascii=False))
