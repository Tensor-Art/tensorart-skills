#!/usr/bin/env python3
"""上传本地文件到 Cloudflare R2
用法: python3 upload_file.py <本地文件路径> [文件名]
输出: JSON {"displayUrl": "...", "accessUrl": "..."}
"""

import json
import mimetypes
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post, get_access_key

def upload_file(file_path, filename):
    """将一个本地文件上传到按站点分配的存储，返回可用于生成的素材地址。"""
    with open(file_path, "rb") as f:
        data = f.read()

    print(f"文件大小: {len(data)} bytes", file=sys.stderr)

    # 1. 获取上传地址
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

    # 2. PUT 上传到 Cloudflare
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    req = Request(upload_url, data=data, method="PUT", headers={"Content-Type": content_type})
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
