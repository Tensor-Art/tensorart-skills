#!/usr/bin/env python3
"""分页查询当前 Access Key 对应账号通过 OpenAPI/Skill 创建的历史任务（只读，0 积分）。
用法: python3 list_tasks.py [--limit 20] [--cursor <taskId>] [--status FINISH] [--tool-name community_text2image]
输出: JSON {"tasks": [...], "nextCursor": "...", "hasMore": true}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post

ALLOWED_STATUSES = {
    "WAITING",
    "START",
    "QUEUE_WAIT",
    "PARSING",
    "PROCESSING",
    "FINISH",
    "EXCEPTION",
    "CANCELED",
}


def list_tasks(
    limit: int = 20,
    cursor: str | None = None,
    status: str | None = None,
    tool_name: str | None = None,
    post_fn=api_post,
) -> dict:
    """调用只读任务列表接口并校验分页与筛选参数。"""
    if limit < 1 or limit > 50:
        raise ValueError(f"--limit 须在 1..50 之间，当前值: {limit}")
    payload: dict = {"limit": limit}
    if cursor is not None and str(cursor).strip() != "":
        c = str(cursor).strip()
        if not c.isdigit() or int(c) <= 0:
            raise ValueError(f"无效的 --cursor: {cursor!r}（须为正整数字符串）")
        payload["cursor"] = c
    if status is not None and status.strip() != "":
        normalized = status.strip().upper()
        if normalized not in ALLOWED_STATUSES:
            allowed = ", ".join(sorted(ALLOWED_STATUSES))
            raise ValueError(f"不支持的 --status {status!r}，可选值: {allowed}")
        payload["status"] = normalized
    if tool_name is not None and tool_name.strip() != "":
        payload["toolName"] = tool_name.strip()

    response = post_fn("task/list", payload)
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"查询任务列表失败 (code={response.get('code')}): {msg}")
    data = response.get("data")
    if not isinstance(data, dict):
        raise RuntimeError(f"服务端未返回有效列表数据: {json.dumps(response, ensure_ascii=False)}")
    return {
        "tasks": data.get("tasks") or [],
        "nextCursor": data.get("nextCursor") or "",
        "hasMore": bool(data.get("hasMore", False)),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="分页查询历史 OpenAPI/Skill 生成任务（0 积分）")
    parser.add_argument("--limit", type=int, default=20, help="每页条数（1..50，默认 20）")
    parser.add_argument("--cursor", default=None, help="上一页返回的 nextCursor")
    parser.add_argument("--status", default=None, help="按状态过滤（WAITING/PROCESSING/FINISH/EXCEPTION/CANCELED 等）")
    parser.add_argument("--tool-name", default=None, help="按工具名过滤（如 community_text2image）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = list_tasks(
            limit=args.limit,
            cursor=args.cursor,
            status=args.status,
            tool_name=args.tool_name,
        )
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
