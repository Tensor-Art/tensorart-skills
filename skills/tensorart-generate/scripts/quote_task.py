#!/usr/bin/env python3
"""为支持报价的工具查询当前积分和确认标识，只读操作。"""

import json
import sys

from _api import api_post


def main():
    """保留调用方的输入数组顺序并返回可供建单使用的报价。"""
    if len(sys.argv) != 3:
        sys.exit("用法: quote_task.py <toolName> '<inputs_json>'")
    inputs = json.loads(sys.argv[2])
    response = api_post("task/quote", {"toolName": sys.argv[1], "inputs": inputs})
    if str(response.get("code")) != "0":
        sys.exit("询价失败，请检查工具、图片和输入参数")
    quote = response["data"]
    if not quote.get("confirmation") or "credits" not in quote:
        sys.exit("服务端未返回完整报价")
    print(json.dumps(quote, ensure_ascii=False))


if __name__ == "__main__":
    main()
