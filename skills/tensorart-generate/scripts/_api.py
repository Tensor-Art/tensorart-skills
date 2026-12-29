"""TensorArt OpenAPI 共享模块"""

from __future__ import annotations

import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

API_HOSTS = {
    "ak_tensorhub_": "https://api.tensorhub.art/openworks/v1",
    "ak_tusi_": "https://openapi.tusiart.cn/openworks/v1",
    "ak_tensor_": "https://openapi.tensor.art/openworks/v1",
}
DEFAULT_BASE_URL = "https://openapi.tensor.art/openworks/v1"


def get_access_key() -> str:
    path = os.path.expanduser("~/.tensor_access_key")
    try:
        with open(path) as f:
            key = f.read().strip()
    except FileNotFoundError:
        print("错误: 未找到 ~/.tensor_access_key", file=sys.stderr)
        print("请先配置: echo \"你的access-key\" > ~/.tensor_access_key", file=sys.stderr)
        sys.exit(1)
    if not key:
        print("错误: ~/.tensor_access_key 内容为空", file=sys.stderr)
        sys.exit(1)
    return key


def _get_base_url(access_key: str) -> str:
    # 按最长前缀优先匹配，防止 ak_tensorhub_ 误匹配 ak_tensor_。
    for prefix, url in sorted(API_HOSTS.items(), key=lambda item: len(item[0]), reverse=True):
        if access_key.startswith(prefix):
            return url
    return DEFAULT_BASE_URL


def api_post(path: str, data: dict, access_key: str | None = None) -> dict:
    if access_key is None:
        access_key = get_access_key()
    url = f"{_get_base_url(access_key)}/{path}"
    body = json.dumps(data).encode()
    req = Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "User-Agent": "TensorArt-Skills/1.1",
        "Accept": "application/json",
        "Echo-Access-Key": access_key,
    })
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read())
    except HTTPError as e:
        err_body = e.read().decode(errors="replace")
        print(f"API 错误: HTTP {e.code} {e.reason}", file=sys.stderr)
        print(err_body, file=sys.stderr)
        sys.exit(1)
    except URLError as e:
        print(f"连接失败: {e.reason}", file=sys.stderr)
        sys.exit(1)
