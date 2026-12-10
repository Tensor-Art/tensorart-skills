# TensorArt Skills

English | [简体中文](README_CN.md)

Official AI Agent Skills for [TensorArt](https://tensor.art) / [吐司 (Tusi)](https://tusi.cn/) — give your AI Agent direct access to TensorArt's image and video generation models through zero-dependency Python scripts.

## Overview

**tensorart-skills** connects AI Agents to the TensorArt / Tusi OpenAPI so they can discover available tools, validate and upload local media, preview exact credit quotes, submit generation jobs, poll long-running video tasks, and download finished assets locally.

- **Works with any `SKILL.md`-compatible agent:** Claude Code, Codex, Cursor, Windsurf, Gemini CLI, and custom agent harnesses.
- **Zero external Python dependencies:** Standard library only (`Python 3.8+`). Optional `ffprobe` / `ffmpeg` enables local duration checks and media trimming before upload.
- **Automatic dual-site routing:** Automatically selects the matching TensorArt Global or Tusi China API endpoint and object storage from your Access Key prefix.

## Available Skills

| Skill | Description |
|-------|-------------|
| **tensorart-generate** | Discover live generation tools, upload images/videos/audio, quote and confirm MiniMax-H3 video tasks, submit jobs, poll long tasks, and download results |

## Capabilities

The live production catalog exposes **29 generation tools** across image generation, image editing, and video creation (run `list_tools.py` to inspect the latest live schema and costs):

- **Text-to-Image:** `MiniMax-H3-Image`, `Qwen-Image 2.1`, `MOSS-Image SFT`, `Nano Banana 2`, `Wan 2.7`, `Z-Image Turbo`, `WAI-Illustrious`, OC character / garment design tools, and more.
- **Image Editing & Utilities:** Image-to-image transformation, style transfer, character/outfit editing, and image enhancement utilities.
- **Video Generation:**
  - **MiniMax-H3 Full Modes** (3 dedicated tools):
    - `text2video_minimax_h3` — Text-to-video (`TXT2VIDEO`).
    - `image2video_minimax_h3` — Image-to-video (`IMG2VIDEO`) supporting first frame only (`I2VA`), last frame only (`L2VA`), or start + end frames (`FL2VA`).
    - `reference2video_minimax_h3` — Multimodal reference-to-video (`REF2VIDEO`) with ordered reference images, videos, and audio clips referenced in prompts via `<Picture 1>`, `<Video 1>`, `<Audio 1>`.
  - **Other Video Models:** `Wan 2.2 / 2.5 / 2.7`, `LTX-2.3`, and `Live Wallpaper`.

### MiniMax-H3 Modes & Parameters

All MiniMax-H3 video tools render at **24 fps** and round frame counts onto the `17n+5` frame grid (for example, an `8s` request produces `192` frames / `8.00s` at `480p`/`768p` and `209` frames / `8.71s` at `1080p`). The optional `options` object defaults to `mode="NORMAL"`, `resolution="480p"`, `aspectRatio="16:9"`, `duration=8`.

| Mode / Resolution | Duration | Steps | Notes |
|-------------------|----------|-------|-------|
| `NORMAL` (`480p` / `768p`) | `4–15s` (integer, default `8s`) | `1–25` (default `15`) | Full quality; supports custom `steps` |
| `FAST` (`480p` / `768p`) | `4–15s` (integer, default `8s`) | Fixed (`4` for REF2VIDEO, `8` for TXT2VIDEO / IMG2VIDEO) | Faster generation; cannot be combined with `1080p` |
| `PIKA_FLEX` (`480p` / `768p`) | `5s`, `10s`, or `15s` only | Fixed (`6`) | Requires explicit `5`/`10`/`15` duration; cannot be combined with `1080p` |
| `1080p` SelfLift (`NORMAL` only) | `4–15s` (integer, default `8s`) | Fixed (`10`) | Native `1080p` upscaled output; with reference video, limited to 1 video + up to 1 image and no audio |

- **Aspect ratios:** `9:16`, `2:3`, `3:4`, `1:1`, `4:3`, `3:2`, `16:9`, `21:9`.
- **H3 LoRAs:** `0–3` `MINIMAX_H3_COMFY` LoRAs via `options.loras`, passing each 64-bit `modelId` as a JSON string (`{"modelId": "<versionId>", "weight": 0.8}`, weight in `[-2, 2]`).
- **Reference media limits (`REF2VIDEO`):** PNG/JPEG/WEBP ≤ 20 MB, MP4/MOV ≤ 50 MB, MP3/WAV ≤ 20 MB; each video/audio clip `2–15s` (total video ≤ 15s, total audio ≤ 15s). `480p`/`768p` supports up to 9 images, 3 videos, and 3 audio files (max 12 total; images 6–9 add +5 credits each).

## Installation & Access Key Setup

Install the skill with the Skills CLI:

```bash
npx skills add https://github.com/Tensor-Art/tensorart-skills --skill tensorart-generate
```

Create an Access Key from your account settings on [TensorArt](https://tensor.art/settings/access-key) (Global) or [吐司 (Tusi)](https://tusi.cn/) (China), then save it locally with restricted permissions:

```bash
echo "your-access-key" > ~/.tensor_access_key
chmod 600 ~/.tensor_access_key
```

### Dual-Site Automatic Routing

Scripts inspect the key prefix in `~/.tensor_access_key` and route API calls and media uploads automatically:

| Key Prefix | Site | API Base URL | Media Upload Storage |
|------------|------|--------------|----------------------|
| `ak_tensor_` | TensorArt (Global) | `https://openapi.tensor.art/openworks/v1` | Cloudflare R2 |
| `ak_tusi_` | 吐司 / Tusi (China) | `https://openapi.tusiart.cn/openworks/v1` | Aliyun OSS |

## Quick Start

Once installed, prompt your AI Agent in plain language:

1. **Text-to-Image**
   > "Use TensorArt `MiniMax-H3-Image` to generate a 1024×1024 cinematic night street photo in Tokyo after rain, neon reflections on wet asphalt."

2. **MiniMax-H3 Video with Mode & Resolution**
   > "Generate a 5-second `PIKA_FLEX` video at 480p 16:9 with MiniMax-H3 showing a paper boat sailing down a sunlit forest stream. Quote the cost first and wait for my confirmation."

3. **MiniMax-H3 Multimodal Reference-to-Video**
   > "Use `reference2video_minimax_h3` with `./hero.png`, `./camera_move.mov`, and `./bgm.wav`. Describe `<Picture 1>` walking through a glowing library following `<Video 1>` camera motion synced to `<Audio 1>`. Quote first before running."

## How It Works

The agent follows a 5-step pipeline:

1. **Discover tools (`list_tools.py`)** — Fetch live tool definitions, input schemas, and estimated compute costs, then recommend matching options.
2. **Prepare & upload media (`upload_file.py` / `prepare_references.py`)** — Validate file headers, sizes, count rules, and optional local durations (`ffprobe`), then upload to Cloudflare R2 or Aliyun OSS.
3. **Quote & confirm (`quote_task.py` → `create_task.py --confirmed-quote`)** — **Required for all 3 MiniMax-H3 video tools.** Call read-only `task/quote` first to inspect exact credits, effective resolution/steps, `17n+5` rounded frame length, reference video billed duration, and resolved LoRAs; only submit after explicit user confirmation using the exact same inputs and `confirmation` token.
4. **Submit & poll status (`create_task.py` → `query_task.py --poll`)** — Track progress (`WAITING` → `PROCESSING` → `FINISH`). For `1080p` or long videos, use an extended polling window (`--max-attempts 150 --interval 5`); if polling times out (exit code `2`), keep polling the original `taskId` rather than resubmitting.
5. **Download results (`download_result.py`)** — Save finished images or MP4 videos locally and report actual credits spent.

## Project Structure

```text
tensorart-skills/
├── README.md
├── README_CN.md
├── LICENSE
├── skills/
│   └── tensorart-generate/
│       ├── SKILL.md
│       └── scripts/
│           ├── _api.py                  # Access Key loading, dual-site routing, HTTP helper
│           ├── list_tools.py            # Fetch live available tools and schemas
│           ├── upload_file.py           # Upload a local file to Cloudflare R2 or Aliyun OSS
│           ├── prepare_references.py    # Validate & upload H3 reference media or start/end frames
│           ├── quote_task.py            # Query read-only credit quote & confirmation token
│           ├── create_task.py           # Submit a generation task (with optional --confirmed-quote)
│           ├── query_task.py            # Single query or polling loop for task status
│           └── download_result.py       # Download generated images/videos locally
└── tests/
    └── test_h3_scripts.py               # Unit tests for H3 validation, quoting, and polling scripts
```

## Script Reference

<details>
<summary>Click to expand CLI script usage and unit test commands</summary>

**Prerequisites:** `Python 3.8+` (standard library only), Access Key saved at `~/.tensor_access_key` (`chmod 600`), optional `ffprobe` / `ffmpeg` for local media duration checks and clipping.

```bash
# 1. List all available tools
python3 skills/tensorart-generate/scripts/list_tools.py

# 2. Upload a single local file (routes to Cloudflare R2 or Aliyun OSS automatically)
python3 skills/tensorart-generate/scripts/upload_file.py /path/to/image.png

# 3a. Prepare ordered multimodal references for reference2video_minimax_h3
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --resolution 480p ./character.png ./motion.mov ./theme.wav

# 3b. Prepare start and/or end frames for image2video_minimax_h3 (I2VA / L2VA / FL2VA)
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --first-frame ./start.png --last-frame ./end.png

# 4. Request a read-only quote for a MiniMax-H3 video tool (0 credits)
python3 skills/tensorart-generate/scripts/quote_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A paper boat drifting down a sunlit stream"},{"type":"OBJECT","value":{"mode":"PIKA_FLEX","resolution":"480p","aspectRatio":"16:9","duration":5}}]'

# 5a. Submit a MiniMax-H3 task using the exact confirmation token from quote_task.py
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A paper boat drifting down a sunlit stream"},{"type":"OBJECT","value":{"mode":"PIKA_FLEX","resolution":"480p","aspectRatio":"16:9","duration":5}}]' \
  --confirmed-quote "<CONFIRMATION_TOKEN>"

# 5b. Submit a standard non-quote tool (e.g. text-to-image: prompt, width, height)
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2image_minimax_h3_image" \
  '[{"type":"STRING","value":"A cinematic rainy Tokyo street at night"},{"type":"INTEGER","value":1024},{"type":"INTEGER","value":1024}]'

# 6. Query task status (single check, default poll, or extended poll for 1080p/long video)
python3 skills/tensorart-generate/scripts/query_task.py <taskId>
python3 skills/tensorart-generate/scripts/query_task.py <taskId> --poll
python3 skills/tensorart-generate/scripts/query_task.py <taskId> --poll --max-attempts 150 --interval 5

# 7. Download a generated image or video
python3 skills/tensorart-generate/scripts/download_result.py "<resultUrl>" ./output.mp4

# 8. Run unit tests
python3 -m unittest discover -s tests -v
```

</details>

## Contributing

1. Create a new folder under `skills/`
2. Add a `SKILL.md` and a `scripts/` directory
3. Add unit tests under `tests/` and update the skills table in `README.md` and `README_CN.md`

## License

[MIT](LICENSE) © 2026 [Tensor-Art](https://github.com/Tensor-Art)
