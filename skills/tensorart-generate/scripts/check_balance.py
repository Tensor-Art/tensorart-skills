#!/usr/bin/env python3
"""查询当前 Access Key 对应站点的可用算力余额（只读操作，消耗 0 积分）。
用法: python3 check_balance.py
输出: JSON {"site": "...", "totalAvailableCredits": ..., "dailyCredits": ..., "dailyResetAt": ..., "purchasedCredits": ..., "activityCredits": ...}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def check_balance(post_fn=api_post) -> dict:
    """调用只读余额查询接口并返回站点隔离后的算力余额明细。"""
    response = post_fn("account/balance", {})
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"查询余额失败 (code={response.get('code')}): {msg}")
    data = response.get("data")
    if not isinstance(data, dict) or "totalAvailableCredits" not in data:
        raise RuntimeError(f"服务端未返回完整余额信息: {json.dumps(response, ensure_ascii=False)}")
    return data


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="查询当前 Access Key 对应站点的只读算力余额（0 积分）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    parse_args(argv)
    try:
        balance = check_balance()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(balance, ensure_ascii=False))


if __name__ == "__main__":
    main()
