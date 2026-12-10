#!/usr/bin/env python3
"""为支持报价的工具查询当前积分、生效参数明细和确认标识（只读操作）。"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def quote_task(tool_name: str, inputs: list, post_fn=api_post) -> dict:
    """调用 task/quote 并校验返回完整性，失败时透传服务端真实报错。"""
    response = post_fn("task/quote", {"toolName": tool_name, "inputs": inputs})
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"询价失败 (code={response.get('code')}): {msg}")
    quote = response.get("data") or {}
    if not quote.get("confirmation") or "credits" not in quote:
        raise RuntimeError(f"服务端未返回完整报价: {json.dumps(response, ensure_ascii=False)}")
    return quote


def main(argv: list[str] | None = None) -> None:
    """保留调用方的输入数组顺序并返回可供建单使用的报价与明细。"""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        sys.exit("用法: quote_task.py <toolName> '<inputs_json>'")
    try:
        inputs = json.loads(args[1])
        quote = quote_task(args[0], inputs)
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(quote, ensure_ascii=False))


if __name__ == "__main__":
    main()
