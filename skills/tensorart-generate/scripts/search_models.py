#!/usr/bin/env python3
"""按站点内容安全策略检索已发布社区开源模型（只读，0 积分，严格白名单脱敏）。
用法: python3 search_models.py [--query anime] [--type CHECKPOINT] [--base-model Illustrious] [--sort MOST_RUN] [--limit 10] [--cursor <id>]
输出: JSON {"models": [...], "nextCursor": "...", "hasMore": true, "totalCount": "..."}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post

ALLOWED_MODEL_TYPES = {
    "CHECKPOINT",
    "LORA",
    "EMBEDDING",
    "TEXTUAL_INVERSION",
    "LYCORIS",
    "LOCON",
    "DORA",
    "LOKR",
    "CONTROLNET",
    "VAE",
}

ALLOWED_SORTS = {
    "RELEVANCE",
    "MOST_RUN",
    "HOT_TODAY",
    "LATEST_UPDATE",
    "NEWEST",
}


def search_models(
    query: str | None = None,
    model_types: list[str] | None = None,
    base_models: list[str] | None = None,
    sort: str | None = None,
    limit: int = 10,
    cursor: str | None = None,
    post_fn=api_post,
) -> dict:
    """调用只读模型检索接口并校验参数边界。"""
    if limit < 1 or limit > 30:
        raise ValueError(f"--limit 须在 1..30 之间，当前值: {limit}")
    payload: dict = {"limit": limit}
    if query is not None and query.strip() != "":
        q = query.strip()
        if len(q) > 64:
            raise ValueError(f"--query 长度不能超过 64 字符，当前长度: {len(q)}")
        payload["query"] = q
    if model_types:
        normalized_types: list[str] = []
        for raw in model_types:
            t = raw.strip().upper()
            if t not in ALLOWED_MODEL_TYPES:
                raise ValueError(
                    f"不支持的 --type {raw!r}，可选值: {', '.join(sorted(ALLOWED_MODEL_TYPES))}"
                )
            if t not in normalized_types:
                normalized_types.append(t)
        payload["modelTypes"] = normalized_types
    if base_models:
        cleaned_bm: list[str] = []
        for raw in base_models:
            bm = raw.strip()
            if not bm:
                raise ValueError("--base-model 不能为空")
            if bm not in cleaned_bm:
                cleaned_bm.append(bm)
        if len(cleaned_bm) > 10:
            raise ValueError(f"--base-model 最多传 10 项，当前: {len(cleaned_bm)}")
        payload["baseModels"] = cleaned_bm
    if sort is not None and sort.strip() != "":
        s = sort.strip().upper()
        if s not in ALLOWED_SORTS:
            raise ValueError(f"不支持的 --sort {sort!r}，可选值: {', '.join(sorted(ALLOWED_SORTS))}")
        payload["sort"] = s
    if cursor is not None and str(cursor).strip() != "":
        c = str(cursor).strip()
        if not c.isdigit() or int(c) <= 0:
            raise ValueError(f"无效的 --cursor: {cursor!r}（须为正整数字符串）")
        payload["cursor"] = c

    response = post_fn("model/search", payload)
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"检索模型失败 (code={response.get('code')}): {msg}")
    data = response.get("data")
    if not isinstance(data, dict):
        raise RuntimeError(f"服务端未返回有效模型列表: {json.dumps(response, ensure_ascii=False)}")
    return {
        "models": data.get("models") or [],
        "nextCursor": data.get("nextCursor") or "",
        "hasMore": bool(data.get("hasMore", False)),
        "totalCount": data.get("totalCount") or "0",
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="检索已发布社区开源模型（只读，0 积分）")
    parser.add_argument("--query", default=None, help="搜索关键词（最多 64 字符）")
    parser.add_argument(
        "--type",
        dest="model_types",
        action="append",
        default=None,
        help="模型类型过滤（可重复传入，如 --type CHECKPOINT --type LORA）",
    )
    parser.add_argument(
        "--base-model",
        dest="base_models",
        action="append",
        default=None,
        help="底模家族过滤（可重复传入，如 --base-model Illustrious --base-model MINIMAX_H3_COMFY）",
    )
    parser.add_argument(
        "--sort",
        default=None,
        help="排序方式（RELEVANCE / MOST_RUN / HOT_TODAY / LATEST_UPDATE / NEWEST）",
    )
    parser.add_argument("--limit", type=int, default=10, help="每页条数（1..30，默认 10）")
    parser.add_argument("--cursor", default=None, help="上一页返回的 nextCursor")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = search_models(
            query=args.query,
            model_types=args.model_types,
            base_models=args.base_models,
            sort=args.sort,
            limit=args.limit,
            cursor=args.cursor,
        )
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
