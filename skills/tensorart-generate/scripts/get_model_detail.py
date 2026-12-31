#!/usr/bin/env python3
"""查询单个模型版本或项目的安全元数据、触发词、推荐参数与文件摘要（只读，0 积分）。
用法: python3 get_model_detail.py --model-id <modelVersionId> | --project-id <projectId>
输出: JSON {"model": {...}}
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def _validate_positive_id(raw: str | None, flag: str) -> str | None:
    if raw is None or str(raw).strip() == "":
        return None
    s = str(raw).strip()
    if not s.isdigit() or int(s) <= 0:
        raise ValueError(f"无效的 {flag}: {raw!r}（须为正整数字符串）")
    return s


def get_model_detail(
    model_id: str | None = None,
    project_id: str | None = None,
    post_fn=api_post,
) -> dict:
    """调用只读模型详情接口并返回脱敏后的模型详情。"""
    mid = _validate_positive_id(model_id, "--model-id")
    pid = _validate_positive_id(project_id, "--project-id")
    if not mid and not pid:
        raise ValueError("必须至少指定 --model-id 或 --project-id 之一")
    payload: dict = {}
    if mid:
        payload["modelId"] = mid
    if pid:
        payload["projectId"] = pid

    response = post_fn("model/detail", payload)
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"查询模型详情失败 (code={response.get('code')}): {msg}")
    data = response.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("model"), dict):
        raise RuntimeError(f"服务端未返回有效模型详情: {json.dumps(response, ensure_ascii=False)}")
    return {"model": data["model"]}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="查询单个社区模型的脱敏元数据与推荐参数（只读，0 积分）")
    parser.add_argument("--model-id", default=None, help="64 位模型版本 ID")
    parser.add_argument("--project-id", default=None, help="64 位模型项目 ID（自动解析最新可用版本）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = get_model_detail(model_id=args.model_id, project_id=args.project_id)
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
