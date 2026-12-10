#!/usr/bin/env python3
"""创建 TensorArt 生成任务
用法: python3 create_task.py <toolName> '<inputs_json>' [--confirmed-quote CONFIRMATION]
输出: JSON {"taskId": "...", "status": "..."}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="按原始有序输入创建任务")
    parser.add_argument("tool_name")
    parser.add_argument("inputs_json")
    parser.add_argument("--confirmed-quote", help="用户已确认的 task/quote 标识")
    args = parser.parse_args(argv)
    payload = {"toolName": args.tool_name, "inputs": json.loads(args.inputs_json)}
    if args.confirmed_quote is not None:
        payload["confirmedQuote"] = args.confirmed_quote
    resp = api_post("task", payload)
    if str(resp.get("code")) != "0":
        print(f"创建任务失败: {json.dumps(resp, ensure_ascii=False)}", file=sys.stderr)
        sys.exit(1)

    task = resp["data"]["task"]
    result = {"taskId": task["id"], "status": task["status"]}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
