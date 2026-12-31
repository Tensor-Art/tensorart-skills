#!/usr/bin/env python3
"""查询 TensorArt 任务状态
用法: python3 query_task.py <taskId> [--poll] [--max-attempts 60] [--interval 3]
  --poll          轮询模式，状态输出到 stderr，结果 JSON 输出到 stdout
  --max-attempts  最大轮询次数（默认 60；1080p/长视频可增大如 150）
  --interval      轮询间隔秒数（默认 3；长视频可用 5）
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post

TERMINAL = {"FINISH", "EXCEPTION", "CANCELED"}


def query_once(task_id: str, post_fn=api_post) -> dict:
    resp = post_fn("task/query", {"taskIds": [task_id]})
    if str(resp.get("code")) != "0":
        raise RuntimeError(f"查询失败: {json.dumps(resp, ensure_ascii=False)}")
    tasks = (resp.get("data") or {}).get("tasks") or []
    if not tasks:
        raise RuntimeError(f"未查到任务 {task_id}")
    return tasks[0]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="查询 TensorArt 任务状态")
    parser.add_argument("task_id", help="任务 ID")
    parser.add_argument("--poll", action="store_true", help="开启轮询直至终态")
    parser.add_argument("--max-attempts", type=int, default=60, help="最大轮询次数（默认 60）")
    parser.add_argument("--interval", type=float, default=3.0, help="轮询间隔秒数（默认 3）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.max_attempts < 1 or args.interval <= 0:
        sys.exit("--max-attempts 须 >= 1 且 --interval 须 > 0")

    try:
        if not args.poll:
            task = query_once(args.task_id)
            print(json.dumps(task, ensure_ascii=False))
            sys.exit(0)

        task: dict = {}
        for i in range(1, args.max_attempts + 1):
            task = query_once(args.task_id)
            status = task.get("status", "UNKNOWN")
            outputs = task.get("outputs") or []
            has_reviewing = status == "FINISH" and any(
                isinstance(o, dict) and o.get("moderationStatus") == "REVIEWING"
                for o in outputs
            )
            if has_reviewing:
                print(f"轮询 #{i}: FINISH (等待内容审核完成...)", file=sys.stderr)
            else:
                print(f"轮询 #{i}: {status}", file=sys.stderr)
            if status in TERMINAL and not has_reviewing:
                if status != "FINISH":
                    reason = " / ".join(
                        p for p in (task.get("failCode"), task.get("failMessage")) if p
                    )
                    if reason:
                        print(f"任务终态 ({status}): {reason}", file=sys.stderr)
                print(json.dumps(task, ensure_ascii=False))
                sys.exit(0 if status == "FINISH" else 1)
            if i < args.max_attempts:
                time.sleep(args.interval)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    print("超时: 任务仍在处理中，请继续使用原 taskId 查询", file=sys.stderr)
    print(json.dumps(task, ensure_ascii=False))
    sys.exit(2)


if __name__ == "__main__":
    main()
