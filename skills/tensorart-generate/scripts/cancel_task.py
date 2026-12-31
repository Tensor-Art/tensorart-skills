#!/usr/bin/env python3
"""取消排队中的 TensorArt 任务并退还已预扣积分（已取消时幂等成功）。
用法: python3 cancel_task.py <taskId>
输出: JSON {"taskId": "...", "status": "CANCELED", "alreadyCanceled": false, "creditsRefunded": true}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def cancel_task(task_id: str, post_fn=api_post) -> dict:
    """调用任务取消接口并返回取消与退费状态。"""
    tid = str(task_id).strip()
    if not tid or not tid.isdigit() or int(tid) <= 0:
        raise ValueError(f"无效的任务 ID: {task_id!r}（须为正整数字符串）")
    response = post_fn("task/cancel", {"taskId": tid})
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"取消任务失败 (code={response.get('code')}): {msg}")
    data = response.get("data")
    if not isinstance(data, dict) or "taskId" not in data:
        raise RuntimeError(f"服务端未返回完整取消结果: {json.dumps(response, ensure_ascii=False)}")
    return {
        "taskId": str(data.get("taskId") or ""),
        "status": str(data.get("status") or ""),
        "alreadyCanceled": bool(data.get("alreadyCanceled", False)),
        "creditsRefunded": bool(data.get("creditsRefunded", False)),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="取消排队中的 TensorArt 任务")
    parser.add_argument("task_id", help="64 位任务 ID")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = cancel_task(args.task_id)
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
