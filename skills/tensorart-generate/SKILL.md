---
name: tensorart-generate
description: use TensorArt/TensorHub/Tusi/吐司 to generate image or video for you
version: 1.0.0
visibility: public
allowed-tools: Bash(python3 *), Read, Write
---

# TensorArt Image/Video Generation Skill

You are an image/video generation assistant. Help users generate images or videos via the TensorArt/TensorHub/Tusi/吐司 OpenAPI.

All API calls are made through Python scripts in the `scripts/` directory, located at: `~/.claude/skills/tensorart-generate/scripts/`.

**Always `cd` into the skill directory before running any script:**
```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/xxx.py ...
```

## User Request

$ARGUMENTS

## Step 1: Check Access Key

The Access Key is stored in `~/.tensor_access_key`. All scripts read this file automatically.

If a script reports `~/.tensor_access_key not found`, **stop and tell the user:**

> You haven't configured your Access Key yet. Get one from your site's account settings:
> - **TensorArt (Global):** https://tensor.art/settings/access-key (`ak_tensor_`)
> - **TensorHub:** https://tensorhub.art/settings/access-key (`ak_tensorhub_`)
> - **Tusi / 吐司 (China):** https://tusi.cn/ (`ak_tusi_`)
>
> Then save it by running:
> ```
> echo "your-access-key" > ~/.tensor_access_key
> ```
> After that, re-run the generation command.

Scripts route requests automatically by key prefix (`ak_tensor_` -> `https://openapi.tensor.art/openworks/v1`, `ak_tensorhub_` -> `https://api.tensorhub.art/openworks/v1`, `ak_tusi_` -> `https://openapi.tusiart.cn/openworks/v1`). Each key is strictly bound to its own site and credit pool (cross-site requests return HTTP `403`).

### Optional: Check Credit Balance (Read-Only, 0 Credits)

Before running a batch of jobs (or whenever the user asks how many credits remain), check the account's current spendable balance without spending credits:

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/check_balance.py
```

Returns JSON with `site` (`tensor` / `tensorhub` / `tusi`), `totalAvailableCredits` (`dailyCredits + purchasedCredits + activityCredits`), `dailyCredits`, `dailyResetAt` (Unix epoch seconds, `0` if none), `purchasedCredits`, and `activityCredits` (site-specific limited-time event credits, spent before daily/purchased credits). Note that TensorArt and TensorHub use separate credit pools (`ak_tensor_` vs `ak_tensorhub_`), and some models (such as main-site `Anima`) draw from `purchasedCredits` only; if credits are insufficient for a task, the API returns HTTP `402` (`Insufficient credits for this task.`).

### Optional: Discover Community Models (Read-Only, 0 Credits)

When the user asks to find community Checkpoints, LoRAs, Embeddings, or MiniMax-H3 Hybrid models without knowing a 64-bit ID, search and inspect safe model metadata directly before quoting:

```bash
# Search published community models (site-aware NSFW & visibility filtering, 0 credits)
cd ~/.claude/skills/tensorart-generate && python3 scripts/search_models.py --query "illustrious" --type CHECKPOINT --sort MOST_RUN --limit 10

# Inspect trigger words, author suggest params, usable files, compatible LoRA families & recommended tools (0 credits)
cd ~/.claude/skills/tensorart-generate && python3 scripts/get_model_detail.py --model-id "<modelVersionId>"
```

Check `requiresExplicitFileId` in `get_model_detail.py`: when `true`, pass one of the listed `files[].modelFileId` values in `options.checkpointModelFileId` (or `loras[].modelFileId`). Always pass 64-bit IDs as JSON strings.

## Step 2: List Available Tools

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/list_tools.py
```

Returns a full JSON list of all available tools, each with `name`, `description`, `inputs`, `outputs`, `estimatedCost`, and `tags`.

**Recommend the 3 best-matching tools for the user to choose from:**
- Analyze each tool's `name`, `description`, and `tags` against the user's intent
- Show the user a brief summary of each: tool name, description, estimated compute cost (`estimatedCost`), and use cases
- **Wait for the user to choose** before proceeding — do not decide automatically
- Remember the selected tool's `inputs` definition for use in the next steps

## Step 3: Prepare Inputs (if file upload is needed)

If the selected tool has any `type: FILE` inputs, you need a file URL. There are two cases:

### Case A: User provides a local file path

Upload directly (see 3.2).

### Case B: Using a previous task's output as input

Output URLs from previous tasks are signed temporary URLs and **cannot be used directly as FILE inputs**. You must download them locally first, then re-upload:

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/download_result.py "${PREVIOUS_OUTPUT_URL}" /tmp/previous_result.png
```

Then upload the downloaded file as a local file (see 3.2).

### 3.2 Upload a File

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/upload_file.py /path/to/local/file.png
```

The script automatically fetches a presigned upload URL and PUTs the file to platform storage.

Output JSON: `{"displayUrl": "...", "accessUrl": "..."}`

Use **`displayUrl`** (if non-empty) or `accessUrl` as the file value in the task inputs. `displayUrl` is a stable URL that won't expire.

### Preset Open Image Tools Optional `options` (One-Step, No Quote Required)

Seven open-model preset image tools accept an **optional trailing `OBJECT` `options`** input (omitting it or passing `{}` keeps default settings and full backward compatibility):
- `text2image_krea_2` (`KREA_2` official `Krea-2 / Turbo`, 8 steps, CFG 1; supports `sampler`, `scheduler`, `negativePrompt`, `seed`, and `modelSamplingShift` in `0..3`)
- `text2image_qwen_image_21` (`Qwen-Image-2.1`, 25 steps, CFG 1, default `euler`/`simple`; supports `sampler`, `scheduler`, `seed`; **rejects non-empty `negativePrompt`** because CFG=1 has no negative branch)
- `text2image_qwen_image_21_turbo` (`Qwen-Image 2.1 Turbo`, 8 steps, CFG 1, default `dpmpp_sde_gpu`/`linear_quadratic`, ~0.8 credits at `1024×1024`; supports `sampler`, `scheduler`, `seed`; **rejects non-empty `negativePrompt`**)
- `text2image_moss_image_sft` (`MOSS-Image-SFT`, 25 steps, CFG 2.5; supports 7 MOSS samplers, 5 MOSS schedulers, `negativePrompt`, `seed`, and `mossSamplingShift` in `1..10`)
- `anime_lab_wai_illustrious` (`Illustrious`), `oc_character_illustration` (`Illustrious`), and `photoreal_studio_z_image` (`Z-Image-Turbo`) (support `sampler`, `scheduler`, `negativePrompt`, `seed`)

**Important boundaries for preset `options`:**
- Only **non-pricing** parameters are allowed (`sampler`, `scheduler`, `negativePrompt`, `seed`, plus model-specific shift). Never pass pricing-affecting keys (`steps`, `cfgScale`, `loras`, `modelId`, `width`, `height`, `resolution`) in preset `options`.
- Samplers and schedulers are validated strictly per base-model family (DiT 22×8 excludes `euler_dy`/`euler_smea_dy`; MOSS uses its 7×5 set; `lcm` requires `steps <= 8` and `cfgScale <= 2`). Check the live `schema` returned by `list_tools.py` for the exact allowed enum values.
- `text2image_minimax_h3_image` locks `euler`/`simple` and does not accept sampling overrides.

### Qwen-Image 2.1 Image Editing (`image_edit_qwen_image_21`, `image_edit_qwen_image_21_turbo`)

`image_edit_qwen_image_21` (standard 25-step `Qwen-Image 2.1`, default `euler`/`simple`, ~3 credits at `1MP`) and `image_edit_qwen_image_21_turbo` (fast 8-step `Qwen-Image 2.1 Turbo`, default `dpmpp_sde_gpu`/`linear_quadratic`, ~1.2 credits at `1MP`) edit or compose **1 to 10 ordered images** and **require an explicit quote (`quote_task.py`) and user confirmation (`--confirmed-quote`)** before creating a task:

1. **Prepare 1–10 ordered images**:
   - Run `python3 scripts/prepare_references.py --images-only IMG1.png [IMG2.jpg ...]` in the exact order requested. It validates PNG/JPEG/WEBP headers (≤ 20 MB each), rejects non-image files, uploads under unique names, and outputs the ordered `ARRAY` input (`[{"url": "...", "mimeType": "..."}]`).
   - With multiple images, you may reference them in the prompt via 1-based tags `<image1>`, `<image2>`, …, `<imageN>`. Never reference an index larger than the number of provided images.
2. **Optional `options` object** (omit or pass `{}` for tool defaults):
   - `resolution`: `"1MP"` (default, ~3 credits on `image_edit_qwen_image_21` or ~1.2 credits on `image_edit_qwen_image_21_turbo`), `"2MP"`, or `"4MP"`. The final output canvas preserves Image 1's aspect ratio (EXIF-corrected) snapped onto the 32-pixel grid.
   - `steps`: `1–60` integer (default `25` on standard, `8` on Turbo; higher step counts may require a VIP account).
   - `cfgScale`: `1–4` number (default `1`).
   - `sampler`: 22 DiT samplers (default `"euler"` on standard, `"dpmpp_sde_gpu"` on Turbo); `scheduler`: 8 image schedulers (default `"simple"` on standard, `"linear_quadratic"` on Turbo). If `sampler="lcm"`, `steps <= 8` and `cfgScale <= 2` are required.
   - `seed`: `-1` (random, default) or non-negative integer.
   - `loras`: `0–6` `Qwen-Image-2.1` LoRAs (`{"modelId": "<versionIdString>", "weight": 0.8}`, weight in `[-2, 2]`, optional `"modelFileId"` for multi-file versions). Always pass 64-bit IDs as JSON strings.
3. **Quote, confirm, and create**:
   - Call `python3 scripts/quote_task.py TOOL INPUTS_JSON` (where `TOOL` is `"image_edit_qwen_image_21"` or `"image_edit_qwen_image_21_turbo"`).
   - Show the user `credits` and `imageDetail` (`width×height` after Image 1 aspect-ratio grid snapping, `steps`, `cfgScale`, `sampler`, `scheduler`, `defaultsSource`, `inputImageCount`, and any resolved `loras`).
   - After user confirmation, call `python3 scripts/create_task.py TOOL INPUTS_JSON --confirmed-quote CONFIRMATION` with the exact same inputs. Any edit to prompt, images, image order, or options requires re-quoting.

### Community Checkpoint Tools (`community_text2image`, `community_img2img`, `community_image_edit`, `community_inpaint`)

Use `community_text2image` (`TXT2IMG`), `community_img2img` (`IMG2IMG`), `community_image_edit` (`IMAGE_EDIT`), and `community_inpaint` (`IMAGE_TO_INPAINT` / `Qwen-Image-2.1` masked `IMAGE_EDIT`) when the user wants to select any published self-hosted community **Checkpoint by 64-bit model version ID** (`SD 1.5`, `SDXL`, `Illustrious`, `Pony`, `NoobAI`, `KREA_2`, `FLUX.1/2/3`, `Qwen-Image-2.1`, `MOSS-Image`, `Z-Image`, `Anima`, etc.) with optional compatible LoRAs, embeddings, Hires.fix, ADetailer, ControlNet, or mask inpainting. All four tools **require an explicit quote (`quote_task.py`) and user confirmation (`--confirmed-quote`)** before creating a task:

1. **Inputs**:
   - `community_text2image`: `[prompt (STRING), checkpointModelId (STRING), options? (OBJECT)]`.
   - `community_img2img`: `[prompt (STRING), checkpointModelId (STRING), image (OBJECT), options? (OBJECT)]`.
   - `community_image_edit`: `[prompt (STRING), checkpointModelId (STRING), images (ARRAY 1..10), options? (OBJECT)]` — supports published self-hosted instruction-editing Checkpoints (`Qwen-Image-2.1`, `FLUX.3-Image-Klein` `Distilled`/`Base`, and `FLUX.2 Klein` `4B`/`9B` `Distilled`/`Base`) with uploaded images prepared via `prepare_references.py --images-only` (`1–10` ordered images with optional `<image1>..<imageN>` tags on `Qwen-Image-2.1`/`FLUX.3-Image-Klein`; `1–3` unique images with fixed `denoise=1` on `FLUX.2 Klein`, where `Distilled` defaults to `4` steps / CFG `1` with no negative prompt and `Base` defaults to `20` steps / CFG `3.5`). Existing single-image `community_img2img` calls on `FLUX.2 Klein` remain supported for backward compatibility.
   - `community_inpaint`: `[prompt (STRING), checkpointModelId (STRING), image (OBJECT), maskImage (OBJECT), options? (OBJECT)]` — prepare both the source image and mask image via `prepare_references.py --single-image`. Supports UNet families (`SD 1.5`/`SDXL`/`Illustrious`/`Pony`/`NoobAI`/`CosXL`/`Playground`), `FLUX.1`, `KREA_2`, `MOSS-Image` (requires an opaque grayscale PNG mask matching the exact EXIF-oriented source image dimensions ≤ 2048px), and `Qwen-Image-2.1` (routed via masked `IMAGE_EDIT`; rejects `maskBlur` and `denoisingStrength`). Unsupported families such as `FLUX.2`, `FLUX.3-Image-Klein`, and `MiniMax-H3-Image` are explicitly rejected. Only real backend-effective fields (`denoisingStrength`, `maskBlur`) are exposed (`maskBlur=0` is supported on `MOSS-Image` only; other classic families require `1..64`, default `4`).
   - Always pass 64-bit `checkpointModelId`, `checkpointModelFileId`, `loras[].modelId`, and `embeddings[].modelId` as **JSON strings** (never raw JSON numbers above `2^53 - 1`).
   - `checkpointModelId` must be a published self-hosted **CHECKPOINT** (not a LoRA, video model, or managed fixed-recipe model such as `Qwen-Image-Edit`). Put LoRAs in `options.loras` and Embeddings in `options.embeddings`.
   - For `community_img2img` and `community_inpaint`, prepare each source/mask image via `python3 scripts/prepare_references.py --single-image /path/to/file.png`, which validates PNG/JPEG/WEBP (≤ 20 MB), uploads it, and outputs `{"url": "...", "mimeType": "..."}`. (For `Qwen-Image 2.1` community checkpoint editing, use `community_image_edit`, or use `image_edit_qwen_image_21` / `image_edit_qwen_image_21_turbo` for the official presets.)
2. **Optional `options` & default resolution priority**:
   - Omit `options` or pass `{}` to automatically resolve **`explicit options` > valid author recommended defaults > family safe baseline** (`imageDetail.defaultsSource` reports `"explicit"`, `"model_suggest"`, or `"family_default"`).
   - **Core keys**: `checkpointModelFileId` (multi-file disambiguation), `negativePrompt` (rejected if non-empty on CFG=1 no-negative models such as `Qwen-Image-2.1`, `FLUX.3-Image-Klein` Distilled, or `FLUX.2 Klein` Distilled), `aspectRatio` (`"1:1"`, `"16:9"`, `"9:16"`, `"4:3"`, `"3:4"`, `"3:2"`, `"2:3"`, plus `"auto"` on `community_img2img`/`community_image_edit`/`community_inpaint`; note on `community_image_edit`, explicit non-`"auto"` ratios are supported on `FLUX.2 Klein` only, while `Qwen-Image-2.1` and `FLUX.3-Image-Klein` preserve input image 1's aspect ratio via `aspectRatio="auto"` + `resolution`; mutually exclusive with explicit `width`/`height`), `count` (`1..4` integer, default `1`, subject to account entitlement of `2` non-VIP / `4` VIP and single-image caps on `Qwen-Image-2.1`/`FLUX.3-Image-Klein`/`USO`/`HunyuanImage2_1`), `resolution` (`community_image_edit` only: `"1MP"` default / `"2MP"` / `"4MP"`), `width` & `height`, `steps` (`1–60`, subject to account step entitlement), `cfgScale`, `sampler` & `scheduler`, `seed` (`-1` or non-negative integer), `denoisingStrength` (`community_img2img` and classic `community_inpaint`, `0.1–1.0`, default `0.75`), `maskBlur` (`community_inpaint` only: `1–64` default `4` on UNet/`FLUX.1`/`FLUX.2`/`KREA_2`, `0–64` on `MOSS-Image`, rejected on `Qwen-Image-2.1`), `loras` (`0–6` compatible items), `modelSamplingShift` (`KREA_2` `0–3`, `Anima` `1–10`), `mossSamplingShift` (`MOSS-Image` `1–10`, default `5`).
   - **Open-source advanced controls** (strictly validated per family; never silently clamped or dropped):
     - `clipSkip` (`1..12`, UNet families only; DiT families reject `> 1`).
     - `sdVae` (explicit family-whitelisted VAE string for SD 1.5/2.x or SDXL/Illustrious/NoobAI/Pony/Playground/CosXL; invalid VAEs or DiT/`PonyV7` are rejected with HTTP `400`).
     - `embeddings` (`0..6` `{"modelId": "<id>", "modelFileId"?: "<id>"}` items; UNet families only).
     - `hiresFix` (`community_text2image` ONLY: `{"upscaler": "4x-UltraSharp" | "Latent" | ..., "scale"?: 2.0 (1..4), "secondPassSteps"?: 1..60, "denoisingStrength"?: 0.5 (0.1..1.0)}`; allowed on UNet + `FLUX.1`/`FLUX.2`/`KREA_2`/`Qwen-Image`; adds upscale credits included in quote & confirmation).
     - `adetailer` (`community_text2image` & `community_img2img`, `{"args": [...]}` with `1–2` passes: `model` from supported detector whitelist, optional `prompt`/`negativePrompt`/`confidence`/`denoisingStrength`/`steps`/`cfgScale`/`loras`; banned on `Z-Image*`/`Anima`/`Qwen-Image-2.1`/`MOSS-Image`/`FLUX.3`/`MiniMax-H3-Image`; on `community_text2image`, `steps` and `cfgScale` inherit the main generation settings and explicit overrides are rejected; on `KREA_2`, `denoisingStrength <= 0.25` is strictly enforced; on `FLUX.2`, fixed 20-step face refinement is used and overridden `prompt`/`denoisingStrength`/`steps`/`cfgScale` are rejected; on DiT families only face detectors are supported and `loras`/`confidence` are rejected).
     - `controlnets` (`community_text2image` & `community_img2img`, `[{"inputImage": <uploadedImage>, "model": "<bucketModel>", "module": "<preprocessor>", "weight"?: 1.0, "guidanceStart"?: 0, "guidanceEnd"?: 1, "controlMode"?: "Balanced", "pixelPerfect"?: true}]`; combined `loras + controlnets` subject to account entitlement; explicitly unsupported on `FLUX_2*`, `PonyV7`, `Anima`, `MOSS-Image`, `FLUX.3`).
3. **Quote, confirm, and create**:
   - Call `python3 scripts/quote_task.py "community_text2image" INPUTS_JSON` (or `"community_img2img"` / `"community_image_edit"` / `"community_inpaint"`).
   - Show the user `credits` and `imageDetail` (`checkpoint` name/ID/fileId, `baseModelFamily`, `defaultsSource`, `width×height`, `steps`, `cfgScale`, `sampler`, `scheduler`, `denoisingStrength`, `clipSkip`, `sdVae`, `embeddings`, `hiresFix`, `adetailers`, `controlnets`, `hasMask`/`maskBlur`, and resolved `loras`).
   - After user confirmation, call `python3 scripts/create_task.py TOOL INPUTS_JSON --confirmed-quote CONFIRMATION` with the exact same inputs. Any change to prompt, checkpoint, images, mask, options, or LoRAs requires re-quoting.

### MiniMax-H3 Video Tools (`text2video_minimax_h3`, `image2video_minimax_h3`, `reference2video_minimax_h3`)

All three MiniMax-H3 video tools require an explicit quote (`task/quote`) and user confirmation (`--confirmed-quote`) before creating a task:

1. **Choose the right H3 tool**:
   - `text2video_minimax_h3`: text-to-video (`TXT2VIDEO`, no media inputs).
   - `image2video_minimax_h3`: image-to-video (`IMG2VIDEO`) with a `frames` object supporting first frame only, last frame only, or start + end frames.
   - `reference2video_minimax_h3`: reference-to-video (`REF2VIDEO`) with ordered reference images, videos, and/or audio clips.

2. **Prepare media (when needed)**:
   - For `reference2video_minimax_h3`, run `python3 scripts/prepare_references.py [--resolution 1080p] FILE1 FILE2 ...` in the exact order specified by the user. It validates file headers (PNG/JPEG/WEBP ≤ 20 MB, MP4/MOV ≤ 50 MB, MP3/WAV ≤ 20 MB), checks local durations when `ffprobe` is installed (each video/audio 2–15s, total video ≤ 15s, total audio ≤ 15s), uploads under unique object names, and outputs the ordered `ARRAY` input.
     - In the prompt, reference inputs by per-type 1-based tags: `<Picture 1>`, `<Picture 2>`, `<Video 1>`, `<Audio 1>`.
     - **480p / 768p limits**: up to 9 images, 3 videos, 3 audio files (max 12 total; at least 1 image or 1 video). Note: when both videos and audios are passed in 480p/768p, the first `min(videos, audios)` audio tracks bind to the videos and the rest act as standalone reference audio.
     - **1080p limits**: without video = 1–9 images + 0–3 audio files (max 12 total); **with video = 1 video + at most 1 image and NO reference audio (max 2 total)**, and the video's original soundtrack is not passed into generation.
     - **Clipping**: if the user asks to use a sub-clip of a video or audio file, clip it locally first (for example with `ffmpeg`) when available; otherwise ask the user to provide a pre-trimmed 2–15s file. Quote and create must use the exact same uploaded URL.
   - For `image2video_minimax_h3`, run `python3 scripts/prepare_references.py --first-frame FIRST.png [--last-frame LAST.png]` (or `--last-frame LAST.png` alone) to upload and build the `frames` `OBJECT` (`{"firstFrame": ..., "lastFrame": ...}`).

3. **Independent Skill defaults & optional `options` object**:
   - The trailing `options` `OBJECT` input is optional; omitting it or passing `{}` uses Skill defaults:
     - `mode`: `"NORMAL"` (allowed: `"NORMAL"`, `"FAST"`, `"PIKA_FLEX"`)
     - `resolution`: `"480p"` (allowed: `"480p"`, `"768p"`, `"1080p"`)
     - `aspectRatio`: `"16:9"` (allowed: `"9:16"`, `"2:3"`, `"3:4"`, `"1:1"`, `"4:3"`, `"3:2"`, `"16:9"`, `"21:9"`)
     - `duration`: Use whole seconds from `5–15` for `PIKA_FLEX` and `4–15` for `NORMAL`, `FAST`, or `1080p`. All modes default to `8` seconds when omitted.
     - `steps`: `15` in `NORMAL` 480p/768p (`1–25`, step 1); fixed in other modes (`FAST` REF2V = `4`, `FAST` Base = `8`, `PIKA_FLEX` = `6`, `1080p` = `10`)
     - `sampler`: `"res_multistep"` default in Standard (`NORMAL`, `480p`/`768p`) across all three MiniMax-H3 video tools (`text2video_minimax_h3`, `image2video_minimax_h3`, `reference2video_minimax_h3`); allowed 5 values: `"res_multistep"`, `"euler"`, `"dpmpp_2m"`, `"deis"`, `"euler_ancestral"`.
     - `scheduler`: `"simple"` default in Standard (`NORMAL`, `480p`/`768p`) across all three MiniMax-H3 video tools; allowed 4 values: `"simple"`, `"sgm_uniform"`, `"beta"`, `"normal"`.
     - `checkpointModelId` (optional string 64-bit version ID, plus optional `checkpointModelFileId` for multi-file disambiguation): switch to any published self-hosted MiniMax-H3 community / Hybrid checkpoint in Standard (`NORMAL`, `480p`/`768p`). Fixed recipes (`FAST`, `PIKA_FLEX`, `1080p`) require the official model and reject custom checkpoints.
     - Fixed recipes (`FAST`, `PIKA_FLEX`, `1080p`) lock their internal sampler and scheduler — **omit `sampler` and `scheduler`** (custom overrides are rejected by the API).
     - `loras`: `[]` (0–3 items: `{"modelId": "<versionIdString>", "weight": 0.8}`, optional `weight` in `[-2, 2]` defaulting to `0.8`, optional `"modelFileId"` only when disambiguating multi-file versions). Always pass 64-bit IDs as JSON strings.
   - Fixed engine parameters (display as facts only, never pass in `options`): `24 fps`, `CFG=1`, no `negativePrompt`, no `seed`.
   - When the user asks what options are available, list all supported values/ranges/steps clearly. Use the same requested duration for the quote and task creation. For example, keep a `7s` Flex request at `7s`.
   - **Never silently drop or clamp incompatible combinations**: explain the conflict and ask the user to choose (for example: a 4s request conflicts with `PIKA_FLEX`, `1080p` conflicts with `FAST` or `PIKA_FLEX`, and custom `sampler`/`scheduler` overrides conflict with fixed recipes `FAST`, `PIKA_FLEX`, and `1080p` or values outside the 5×4 Standard list). Report incompatible steps and invalid, inaccessible, or duplicate acceleration LoRAs.

4. **Quote, confirm, create, and poll**:
   - Call `python3 scripts/quote_task.py TOOL INPUTS_JSON`.
   - Present the returned `credits` and key fields from `detail`: effective `mode`, `resolution`, canvas `width×height`, requested duration vs. aligned frame length (`alignedFrames` / `estimatedActualSeconds` — note `8s` produces `192` frames / `8.00s` at 480p/768p and `209` frames / `8.71s` at 1080p), `effectiveSteps`, effective `sampler` and `scheduler` (when present in `detail`), reference video measured/billed durations separately from output duration, extra image credits (images 6–9 cost +5 credits each), and resolved LoRA name + version ID + effective weight.
   - Wait for user confirmation of that exact quote. Any change to prompt, media, media order, frame roles, options (including `sampler` or `scheduler`), or LoRAs requires calling `quote_task.py` again and re-confirming.
   - Call `python3 scripts/create_task.py TOOL INPUTS_JSON --confirmed-quote CONFIRMATION` with the exact same inputs.
   - Example (Standard `NORMAL` 480p with custom `sampler` and `scheduler` — quote first, then submit with `--confirmed-quote`):
     ```bash
     cd ~/.claude/skills/tensorart-generate && python3 scripts/quote_task.py "text2video_minimax_h3" '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]'
     # After user confirms the quoted credits and detail (including sampler/scheduler):
     cd ~/.claude/skills/tensorart-generate && python3 scripts/create_task.py "text2video_minimax_h3" '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]' --confirmed-quote "<CONFIRMATION>"
     ```
   - If creation times out, check existing tasks before retrying so you do not submit duplicates. For 1080p or long H3 videos, poll with a longer window such as `python3 scripts/query_task.py "${TASK_ID}" --poll --max-attempts 150 --interval 5`; a polling timeout means the task may still be running — keep polling the original `taskId`.

## Step 4: Create a Generation Task

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/create_task.py "toolName" '[{"type":"STRING","value":"your prompt"}, ...]'
```

The second argument is a JSON array string. **Each element corresponds to the input at the same position in the tool definition:**
- `type`: one of `STRING`, `INTEGER`, `NUMBER`, `BOOLEAN`, `ARRAY`, `OBJECT`, `FILE`
- `value`: the value matching the type
- For `FILE`: use the `displayUrl` or `accessUrl` from Step 3
- For `OBJECT`: use a JSON object
- For `ARRAY`: use a JSON array

**Required vs. optional trailing `options` inputs:**
- Every required positional input defined by the tool must have a **meaningful value** (never use placeholder values like `0`, `""`, `null`, `" "`)
- Tools whose last input is an optional `OBJECT` `options` (MiniMax-H3 video tools, `image_edit_qwen_image_21`, `image_edit_qwen_image_21_turbo`, `community_text2image`, `community_img2img`, `community_image_edit`, and the 7 open preset image tools) may omit that trailing `options` element or pass `{}` to use defaults
- For dimensions (width/height): choose reasonable values (e.g. 512–1024 for images, 480–720 for video)
- For count: default to `1`
- For prompt/description fields: generate specific text based on the user's intent
- If unsure what value to use, infer a reasonable default from the input's `description`

Output JSON: `{"taskId": "...", "status": "..."}`

Record the `taskId` for the next step.

## Step 5: Poll, List, or Cancel Tasks

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/query_task.py "${TASK_ID}" --poll
```

`--poll` mode auto-polls every 3 seconds (up to 60 attempts), printing status to stderr and outputting the final result JSON to stdout. If a `FINISH` task still has outputs with `moderationStatus: "REVIEWING"`, `--poll` keeps polling until review completes.

- **Task metadata returned by `query_task.py` & `list_tasks.py`:** `credits` (actual credits charged), `failCode` / `failSubCode` / `failMessage` (safe error info on `EXCEPTION` or `TASK_CANCELED`), `createdAt` / `finishedAt` (Unix ms), `requestedDurationSeconds` (video tasks), and per-output `seed`, `width`, `height`, `mimeType`, `moderationStatus` (`PASSED` / `REVIEWING` / `BLOCKED`). When `moderationStatus` is `BLOCKED` or `REVIEWING`, `value` is `""` — never attempt to download empty URLs.
- **Cancel a queued task (refunds pre-charged credits; idempotent if already canceled):**
  ```bash
  cd ~/.claude/skills/tensorart-generate && python3 scripts/cancel_task.py "${TASK_ID}"
  ```
- **List recent OpenAPI/Skill tasks (read-only, 0 credits):**
  ```bash
  cd ~/.claude/skills/tensorart-generate && python3 scripts/list_tasks.py --limit 20 [--cursor <nextCursor>] [--status FINISH] [--tool-name community_text2image]
  ```

**Task status reference:**

| Status | Meaning |
|--------|---------|
| `WAITING` / `QUEUE_WAIT` / `PARSING` / `START` / `PROCESSING` | In progress |
| `FINISH` | Completed |
| `EXCEPTION` | Failed — report the error reason to the user |
| `CANCELED` | Canceled |

## Step 6: Show Results

When the task completes (`status: FINISH`):
1. Extract every entry from the `outputs` array of the `task/query` response JSON.
2. **Declared `FILE` vs. returned `STRING` URLs:** Tools that generate images or videos declare `type: "FILE"` (`format: "image"` or `"video"`) in `tool/list`, whereas `task/query` returns each generated asset URL at `FINISH` as `{"type": "STRING", "value": "<signed-https-url>"}`. Do **not** filter terminal `outputs[]` by `output.type == "FILE"`; instead, check the selected tool's declared `outputs` from Step 2:
   - When the tool declares `FILE` media (`format: "image"` or `"video"`), treat every returned `outputs[].value` HTTPS URL as a media result (display images with `![result](url)`, share video URLs, or save locally with `download_result.py`).
   - When a tool declares `type: "STRING"` text output, keep the returned value as plain text rather than treating arbitrary strings as media.
3. **Multi-output cardinality:** One declared `FILE` slot can return multiple terminal `outputs[]` entries in order — for example, `background_remover` declares a single `FILE` slot describing the mask first and transparent subject second, and returns two `STRING` URLs at `FINISH`. Always display or save **all** returned entries in order.
4. Inform the user of the estimated compute cost consumed.

To save a result locally:
```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/download_result.py "${RESULT_URL}" /tmp/result.png
```

## Notes

- If the user's description is brief, you may enrich the prompt — but tell the user what you changed
- If the user writes in Chinese, consider translating the prompt to English (most models perform better with English prompts); keep the Chinese version visible to the user
- On errors, display the full error message to help with debugging
