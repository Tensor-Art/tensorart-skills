#!/usr/bin/env python3
"""为支持报价的工具查询当前积分、生效参数明细和确认标识（只读操作）。"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _api import api_post


def quote_task(tool_name: str, inputs: list, post_fn=None) -> dict:
    """调用 task/quote 并校验返回完整性，失败时透传服务端真实报错。"""
    if post_fn is None:
        post_fn = api_post
    response = post_fn("task/quote", {"toolName": tool_name, "inputs": inputs})
    if str(response.get("code")) != "0":
        msg = response.get("message") or json.dumps(response, ensure_ascii=False)
        raise RuntimeError(f"询价失败 (code={response.get('code')}): {msg}")
    quote = response.get("data") or {}
    if not quote.get("confirmation") or "credits" not in quote:
        raise RuntimeError(f"服务端未返回完整报价: {json.dumps(response, ensure_ascii=False)}")
    return quote


def format_quote_summary(quote: dict) -> str:
    """将报价结果整理为简明确认摘要（仅展示非空字段，保留原始 JSON 透传）。"""
    parts: list[str] = []
    if "credits" in quote:
        parts.append(f"credits={quote['credits']}")

    detail = quote.get("detail")
    if isinstance(detail, dict):
        for label, key in (("mode", "mode"), ("resolution", "resolution")):
            val = detail.get(key)
            if isinstance(val, str) and val.strip():
                parts.append(f"{label}={val.strip()}")
        width = detail.get("width")
        height = detail.get("height")
        if width and height:
            parts.append(f"{width}x{height}")
        duration = detail.get("requestedDurationSeconds")
        if duration:
            parts.append(f"duration={duration}s")
        steps = detail.get("effectiveSteps")
        if steps:
            parts.append(f"steps={steps}")
        for key in ("sampler", "scheduler"):
            val = detail.get(key)
            if isinstance(val, str) and val.strip():
                parts.append(f"{key}={val.strip()}")
    else:
        image_detail = quote.get("imageDetail")
        if isinstance(image_detail, dict):
            family = image_detail.get("baseModelFamily")
            if isinstance(family, str) and family.strip():
                parts.append(f"family={family.strip()}")
            width = image_detail.get("width")
            height = image_detail.get("height")
            if width and height:
                parts.append(f"{width}x{height}")
            steps = image_detail.get("steps")
            if steps:
                parts.append(f"steps={steps}")
            for key in ("sampler", "scheduler", "defaultsSource"):
                val = image_detail.get(key)
                if isinstance(val, str) and val.strip():
                    parts.append(f"{key}={val.strip()}")
            clip_skip = image_detail.get("clipSkip")
            if clip_skip and int(clip_skip) > 1:
                parts.append(f"clipSkip={clip_skip}")
            sd_vae = image_detail.get("sdVae")
            if isinstance(sd_vae, str) and sd_vae.strip() and sd_vae.strip() != "Automatic":
                parts.append(f"sdVae={sd_vae.strip()}")
            embs = image_detail.get("embeddings")
            if isinstance(embs, list) and len(embs) > 0:
                parts.append(f"embeddings={len(embs)}")
            hires = image_detail.get("hiresFix")
            if isinstance(hires, dict) and hires.get("upscaler"):
                parts.append(f"hires={hires['upscaler']}({hires.get('width')}x{hires.get('height')})")
            ads = image_detail.get("adetailers")
            if isinstance(ads, list) and len(ads) > 0:
                parts.append(f"adetailer={len(ads)}")
            cns = image_detail.get("controlnets")
            if isinstance(cns, list) and len(cns) > 0:
                parts.append(f"controlnet={len(cns)}")
            if image_detail.get("hasMask"):
                parts.append(f"inpaint(maskBlur={image_detail.get('maskBlur', 0)})")

    return " | ".join(parts)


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
    summary = format_quote_summary(quote)
    if summary:
        print(f"报价摘要: {summary}", file=sys.stderr)
    print(json.dumps(quote, ensure_ascii=False))


if __name__ == "__main__":
    main()
