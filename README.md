# TensorArt Skills

English | [简体中文](README_CN.md)

Official AI Agent Skills for [TensorArt](https://tensor.art) / [TensorHub](https://tensorhub.art) / [吐司 (Tusi)](https://tusi.cn/) — give your AI Agent direct access to TensorArt's image and video generation models through zero-dependency Python scripts.

## Overview

**tensorart-skills** connects AI Agents to the TensorArt / TensorHub / Tusi OpenAPI so they can discover available tools, validate and upload local media, preview exact credit quotes, submit generation jobs, poll long-running video tasks, and download finished assets locally.

- **Works with any `SKILL.md`-compatible agent:** Claude Code, Codex, Cursor, Windsurf, Gemini CLI, and custom agent harnesses.
- **Zero external Python dependencies:** Standard library only (`Python 3.8+`). Optional `ffprobe` / `ffmpeg` enables local duration checks and media trimming before upload.
- **Automatic three-site routing:** Automatically selects the matching TensorArt Global, TensorHub, or Tusi China API endpoint from your Access Key prefix, keeping each site's credit pool strictly isolated.

## Available Skills

| Skill | Description |
|-------|-------------|
| **tensorart-generate** | Check account credit balance, discover live generation tools, upload images/videos/audio, quote and confirm dynamic image/video tasks (MiniMax-H3 video including community checkpoints, Qwen-Image 2.1 editing, and community Checkpoint T2I/I2I/Image-Edit including FLUX.2 Klein, `aspectRatio`, and multi-image `count`), tune optional samplers/schedulers, submit/cancel/list jobs, inspect rich result metadata (`seed`/`credits`/`moderationStatus`), poll long tasks, and download results |

## Capabilities

The live catalog exposes **37 generation tools** across image generation, image editing, mask inpainting, community checkpoint workflows, and video creation (run `list_tools.py` to inspect the latest live schema and costs):

- **Read-Only Model Discovery (`search_models.py`, `get_model_detail.py`, 0 credits):** Search published community Checkpoints, LoRAs, Embeddings, and MiniMax-H3 Hybrid models with site-aware visibility/content-rating filtering; inspect trigger words, author recommended parameters, usable file IDs (`requiresExplicitFileId`), compatible LoRA families, and recommended tools.
- **Account Balance Check (`check_balance.py`, 0 credits):** Inspect `totalAvailableCredits`, `dailyCredits`, `dailyResetAt`, `purchasedCredits`, and `activityCredits` for the active Access Key's site before launching batches (insufficient balance on task submission returns HTTP `402`).
- **Text-to-Image:** `Krea 2` (`text2image_krea_2`), `Qwen-Image 2.1 Turbo` (`text2image_qwen_image_21_turbo`, fast 8-step ~0.8 credits), `Qwen-Image 2.1`, `MiniMax-H3-Image`, `MOSS-Image SFT`, `Nano Banana 2`, `Wan 2.7`, `Z-Image Turbo`, `WAI-Illustrious`, OC character / garment design tools, and more.
  - **Optional Sampler & Scheduler Controls:** Seven open preset image tools (`text2image_krea_2`, `text2image_qwen_image_21`, `text2image_qwen_image_21_turbo`, `text2image_moss_image_sft`, `anime_lab_wai_illustrious`, `oc_character_illustration`, `photoreal_studio_z_image`) accept an optional trailing `options` object (`sampler`, `scheduler`, `negativePrompt` where supported, `seed`, plus `modelSamplingShift` on Krea 2 and `mossSamplingShift` on MOSS-Image SFT) with zero extra quote step.
- **Community Checkpoint Workflows (Quote-Required):**
  - **`community_text2image` & `community_img2img`:** Run any published community Checkpoint by 64-bit `checkpointModelId` (`SD 1.5`, `SDXL`, `Illustrious`, `Pony`, `NoobAI`, `KREA_2`, `FLUX.1/2/3`, `Qwen-Image-2.1` T2I, `MOSS-Image`, `Z-Image`, `Anima`, etc.) with automatic author recommended defaults / family default resolution (`defaultsSource`), `0–6` compatible cross-family LoRAs, family-validated `sampler`/`scheduler`, preset `aspectRatio` (`1:1`, `16:9`, `9:16`, `4:3`, `3:4`, `3:2`, `2:3`, plus `auto` on `img2img`) or custom `width`/`height`, batch `count` (`1–4`, subject to account entitlement and single-image model caps), custom `steps`/`cfgScale`, `denoisingStrength` (`0.1–1.0`, default `0.75`) for image-to-image, and **open-source advanced controls** (`clipSkip`, whitelisted `sdVae`, `embeddings`, `hiresFix` on `community_text2image`, `adetailer` up to 2 passes, and `controlnets`).
  - **`community_image_edit`:** Multi-image instruction editing using any published native editing Checkpoint (`Qwen-Image-2.1`, `FLUX.3-Image-Klein` `Distilled`/`Base` with `1–10` ordered images, and `FLUX.2 Klein` `4B`/`9B` `Distilled`/`Base` with `1–3` images) by 64-bit `checkpointModelId`, with `aspectRatio` (`auto` or explicit ratios), `1MP`/`2MP`/`4MP` canvas budgets (or explicit `width`/`height`), batch `count` (`1–4` where supported), author recommended defaults, and `0–6` compatible LoRAs.
  - **`community_inpaint`:** Mask-guided inpainting using published self-hosted Checkpoints (UNet, `FLUX.1`, `KREA_2`, `MOSS-Image`, and `Qwen-Image-2.1`), exposing real backend-effective `denoisingStrength` and `maskBlur` controls with quote confirmation.
- **Task Control & Rich Result Metadata (`query_task.py`, `cancel_task.py`, `list_tasks.py`):** Inspect actual `credits`, per-output `seed`/`width`/`height`/`mimeType`/`moderationStatus` (`PASSED`/`REVIEWING`/`BLOCKED`), safe `failCode`/`failMessage`, and `createdAt`/`finishedAt`; cancel queued tasks with automatic credit refund (`cancel_task.py`); and paginate recent OpenAPI/Skill tasks (`list_tasks.py`, 0 credits).
- **Image Editing & Utilities:**
  - **`image_edit_qwen_image_21` & `image_edit_qwen_image_21_turbo` (Quote-Required):** Multi-image editing with `1–10` ordered images (`<image1>`..`<imageN>`), `1MP`/`2MP`/`4MP` pixel budgets (EXIF-aware aspect ratio snapped to 32px grid), custom `steps` (`1–60`; standard defaults to `25` steps `euler`/`simple` ~3 credits at `1MP`, Turbo defaults to `8` steps `dpmpp_sde_gpu`/`linear_quadratic` ~1.2 credits at `1MP`), `cfgScale` (`1–4`), `22` samplers × `8` schedulers, and `0–6` `Qwen-Image-2.1` LoRAs.
  - Style transfer, character/outfit editing, and image enhancement utilities.
- **Video Generation:**
  - **MiniMax-H3 Full Modes** (3 dedicated tools):
    - `text2video_minimax_h3` — Text-to-video (`TXT2VIDEO`).
    - `image2video_minimax_h3` — Image-to-video (`IMG2VIDEO`) supporting first frame only, last frame only, or start + end frames.
    - `reference2video_minimax_h3` — Multimodal reference-to-video (`REF2VIDEO`) with ordered reference images, videos, and audio clips referenced in prompts via `<Picture 1>`, `<Video 1>`, `<Audio 1>`.
  - **Other Video Models:** `Wan 2.2 / 2.5 / 2.7`, `LTX-2.3`, and `Live Wallpaper`.

### MiniMax-H3 Modes & Parameters

All MiniMax-H3 video tools render at **24 fps** and align frame counts onto the model frame grid (exact frame count and duration are returned by `quote_task.py`). The optional `options` object defaults to `mode="NORMAL"`, `resolution="480p"`, `aspectRatio="16:9"`, `duration=8`.

| Mode / Resolution | Duration | Steps | Sampler / Scheduler | Notes |
|-------------------|----------|-------|---------------------|-------|
| `NORMAL` (`480p` / `768p`) | `4–15s` (integer, default `8s`) | `1–25` (default `15`) | Optional 5×4 (`res_multistep` / `simple` default) | Full quality; supports custom `steps`, `sampler`, `scheduler`, and community `checkpointModelId` |
| `FAST` (`480p` / `768p`) | `4–15s` (integer, default `8s`) | Fixed (`4` for REF2VIDEO, `8` for TXT2VIDEO / IMG2VIDEO) | Fixed recipe (omit) | Faster generation; cannot be combined with `1080p`; rejects custom `sampler`/`scheduler` |
| `PIKA_FLEX` (`480p` / `768p`) | `5–15s` (whole seconds, default `8s`) | Fixed (`6`) | Fixed recipe (omit) | Incompatible with `1080p`; rejects custom `sampler`/`scheduler` |
| `1080p` (`NORMAL` only) | `4–15s` (integer, default `8s`) | Fixed (`10`) | Fixed recipe (omit) | High-definition `1080p` output; rejects custom `sampler`/`scheduler`; with reference video, limited to 1 video + up to 1 image and no audio |

- **Standard (`NORMAL`, `480p`/`768p`) sampler & scheduler (optional across `text2video_minimax_h3`, `image2video_minimax_h3`, and `reference2video_minimax_h3`):**
  - `sampler` (5 options): `res_multistep` (default), `euler`, `dpmpp_2m`, `deis`, `euler_ancestral`
  - `scheduler` (4 options): `simple` (default), `sgm_uniform`, `beta`, `normal`
  - Fixed recipes (`FAST`, `PIKA_FLEX`, `1080p`) lock their internal sampling settings — omit `sampler` and `scheduler` (custom overrides are rejected by the API).
- **Aspect ratios:** `9:16`, `2:3`, `3:4`, `1:1`, `4:3`, `3:2`, `16:9`, `21:9`.
- **H3 LoRAs:** `0–3` MiniMax-H3 LoRAs via `options.loras`, passing each 64-bit `modelId` as a JSON string (`{"modelId": "<versionId>", "weight": 0.8}`, weight in `[-2, 2]`).
- **Reference media limits (`REF2VIDEO`):** PNG/JPEG/WEBP ≤ 20 MB, MP4/MOV ≤ 50 MB, MP3/WAV ≤ 20 MB; each video/audio clip `2–15s` (total video ≤ 15s, total audio ≤ 15s). `480p`/`768p` supports up to 9 images, 3 videos, and 3 audio files (max 12 total; images 6–9 add +5 credits each).

## Installation & Access Key Setup

Install the skill with the Skills CLI:

```bash
npx skills add https://github.com/Tensor-Art/tensorart-skills --skill tensorart-generate
```

Create an Access Key from your account settings on [TensorArt](https://tensor.art/settings/access-key) (Global), [TensorHub](https://tensorhub.art/settings/access-key), or [吐司 (Tusi)](https://tusi.cn/) (China), then save it locally with restricted permissions:

```bash
echo "your-access-key" > ~/.tensor_access_key
chmod 600 ~/.tensor_access_key
```

### Three-Site Automatic Routing

Scripts inspect the key prefix in `~/.tensor_access_key` and route API calls and media uploads automatically (each key prefix is strictly bound to its matching site and credit pool; cross-site requests return HTTP `403`):

| Key Prefix | Site | API Base URL |
|------------|------|--------------|
| `ak_tensor_` | TensorArt (Global) | `https://openapi.tensor.art/openworks/v1` |
| `ak_tensorhub_` | TensorHub | `https://api.tensorhub.art/openworks/v1` |
| `ak_tusi_` | 吐司 / Tusi (China) | `https://openapi.tusiart.cn/openworks/v1` |

## Quick Start

Once installed, prompt your AI Agent in plain language:

1. **Text-to-Image with Sampler/Scheduler Control (`Krea 2`)**
   > "Use `text2image_krea_2` at 1024×1024 with `sampler="dpmpp_2m"`, `scheduler="beta"`, and `modelSamplingShift=1.5` to generate a sunlit architectural glass greenhouse."

2. **Community Checkpoint Text-to-Image / Image-to-Image (Quote First)**
   > "Use `community_text2image` with checkpoint `880925362073133739` and LoRA `915468323745963917` (weight `0.75`) at `832×1216`, `20` steps, `dpmpp_2m`/`karras`. Quote the credits and resolved model details first before generating."

3. **Qwen-Image 2.1 Multi-Image Editing (Quote First)**
   > "Edit `./portrait.png` (`<image1>`) using lighting from `./sunset.jpg` (`<image2>`) with `image_edit_qwen_image_21` at `2MP` and 30 steps. Quote the exact credits and final canvas size before submitting."

4. **MiniMax-H3 Video with Mode & Resolution**
   > "Generate a 7-second `PIKA_FLEX` video at 480p 16:9 with MiniMax-H3 showing a paper boat sailing down a sunlit forest stream. Quote the cost first and wait for my confirmation."

5. **MiniMax-H3 Multimodal Reference-to-Video**
   > "Use `reference2video_minimax_h3` with `./hero.png`, `./camera_move.mov`, and `./bgm.wav`. Describe `<Picture 1>` walking through a glowing library following `<Video 1>` camera motion synced to `<Audio 1>`. Quote first before running."

## How It Works

The agent follows a 5-step pipeline:

1. **Discover tools (`list_tools.py`)** — Fetch live tool definitions, input schemas, and estimated compute costs, then recommend matching options.
2. **Prepare & upload media (`upload_file.py` / `prepare_references.py`)** — Validate file headers, sizes, count rules (`--single-image` for `community_img2img`, `--images-only` for 1–10 edit images, `--first-frame`/`--last-frame` for I2V, or multimodal H3 references), and optional local durations (`ffprobe`), then upload via the platform presigned upload URL.
3. **Quote & confirm (`quote_task.py` → `create_task.py --confirmed-quote`)** — **Required for all 3 MiniMax-H3 video tools, `image_edit_qwen_image_21`, `image_edit_qwen_image_21_turbo`, `community_text2image`, `community_img2img`, and `community_image_edit`.** Call read-only `task/quote` first to inspect exact credits and `detail` (video mode, resolution, frames, steps, and effective `sampler`/`scheduler` when applicable) or `imageDetail` (resolved checkpoint, `defaultsSource`, canvas size, steps, sampler/scheduler, `denoisingStrength`, and resolved LoRAs); only submit after explicit user confirmation using the exact same inputs and `confirmation` token. You can also call `check_balance.py` (0 credits) anytime to inspect remaining daily, purchased, and activity credits.
4. **Submit & poll status (`create_task.py` → `query_task.py --poll`)** — Track progress (`WAITING` → `PROCESSING` → `FINISH`). For `1080p` or long videos, use an extended polling window (`--max-attempts 150 --interval 5`); if polling times out (exit code `2`), keep polling the original `taskId` rather than resubmitting.
5. **Download results (`download_result.py`)** — At `status: "FINISH"`, `task/query` returns generated media for declared `FILE` tools as one or more `{"type": "STRING", "value": "<https-url>"}` entries in `outputs[]` (for example, `background_remover` returns both the mask and transparent subject URLs for one declared slot). Iterate through every returned entry, save images or MP4 videos locally with `download_result.py`, and report credits spent.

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
│           ├── _api.py                  # Access Key loading, three-site routing, HTTP helper
│           ├── check_balance.py         # Query read-only credit balance for the active site
│           ├── search_models.py         # Search published community models (site-aware, 0 credits)
│           ├── get_model_detail.py      # Inspect sanitized model metadata, trigger words & files
│           ├── list_tools.py            # Fetch live available tools and schemas
│           ├── upload_file.py           # Upload a local file to platform storage
│           ├── prepare_references.py    # Validate & upload H3 reference media or start/end frames
│           ├── quote_task.py            # Query read-only credit quote & confirmation token
│           ├── create_task.py           # Submit a generation task (with optional --confirmed-quote)
│           ├── query_task.py            # Single query or polling loop for task status
│           ├── cancel_task.py           # Cancel a queued task and refund credits (idempotent)
│           ├── list_tasks.py            # Paginate recent OpenAPI/Skill tasks (0 credits)
│           └── download_result.py       # Download generated images/videos locally
└── tests/
    └── test_h3_scripts.py               # Unit tests for H3 validation, quoting, and polling scripts
```

## Script Reference

<details>
<summary>Click to expand CLI script usage and unit test commands</summary>

**Prerequisites:** `Python 3.8+` (standard library only), Access Key saved at `~/.tensor_access_key` (`chmod 600`), optional `ffprobe` / `ffmpeg` for local media duration checks and clipping.

```bash
# 0. Check remaining account credit balance (read-only, 0 credits)
python3 skills/tensorart-generate/scripts/check_balance.py

# 1. List all available tools
python3 skills/tensorart-generate/scripts/list_tools.py

# 2. Upload a single local file to platform storage
python3 skills/tensorart-generate/scripts/upload_file.py /path/to/image.png

# 3a. Prepare ordered multimodal references for reference2video_minimax_h3
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --resolution 480p ./character.png ./motion.mov ./theme.wav

# 3b. Prepare start and/or end frames for image2video_minimax_h3
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --first-frame ./start.png --last-frame ./end.png

# 3c. Prepare 1-10 ordered images for image_edit_qwen_image_21 / _turbo or community_image_edit
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --images-only ./portrait.png ./lighting_ref.jpg

# 3d. Prepare a single source image object for community_img2img
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --single-image ./source.png

# 4a. Request a read-only quote for MiniMax-H3 (Standard NORMAL with custom sampler/scheduler, or fixed PIKA_FLEX omitting both; 0 credits)
python3 skills/tensorart-generate/scripts/quote_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]'

python3 skills/tensorart-generate/scripts/quote_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A paper boat drifting down a sunlit stream"},{"type":"OBJECT","value":{"mode":"PIKA_FLEX","resolution":"480p","aspectRatio":"16:9","duration":7}}]'

# 4b. Request a read-only quote for image_edit_qwen_image_21 (0 credits)
python3 skills/tensorart-generate/scripts/quote_task.py \
  "image_edit_qwen_image_21" \
  '[{"type":"STRING","value":"Blend <image1> into the sunset lighting of <image2>"},{"type":"ARRAY","value":[{"url":"<URL1>","mimeType":"image/png"},{"url":"<URL2>","mimeType":"image/jpeg"}]},{"type":"OBJECT","value":{"resolution":"1MP","steps":25,"sampler":"euler","scheduler":"simple"}}]'

# 4c. Request a read-only quote for community_text2image by Checkpoint ID (0 credits)
python3 skills/tensorart-generate/scripts/quote_task.py \
  "community_text2image" \
  '[{"type":"STRING","value":"A serene lantern courtyard in rain"},{"type":"STRING","value":"880925362073133739"},{"type":"OBJECT","value":{"width":832,"height":1216,"steps":20,"sampler":"dpmpp_2m","scheduler":"karras","loras":[{"modelId":"915468323745963917","weight":0.75}]}}]'

# 4d. Request a read-only quote for community_image_edit by Checkpoint ID (0 credits)
python3 skills/tensorart-generate/scripts/quote_task.py \
  "community_image_edit" \
  '[{"type":"STRING","value":"Restyle <image1> with warm golden hour lighting"},{"type":"STRING","value":"1050163044371438618"},{"type":"ARRAY","value":[{"url":"<URL1>","mimeType":"image/png"}]},{"type":"OBJECT","value":{"resolution":"1MP"}}]'

# 5a. Submit a quoted task using the exact inputs and confirmation token from quote_task.py
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]' \
  --confirmed-quote "<CONFIRMATION_TOKEN>"

# 5b. Submit a preset image tool with optional sampler/scheduler options (no quote required)
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2image_krea_2" \
  '[{"type":"STRING","value":"A sunlit architectural glass greenhouse"},{"type":"INTEGER","value":1024},{"type":"INTEGER","value":1024},{"type":"OBJECT","value":{"sampler":"dpmpp_2m","scheduler":"beta","modelSamplingShift":1.5}}]'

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
