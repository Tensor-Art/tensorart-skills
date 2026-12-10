---
name: tensorart-generate
description: use TensorArt/Tusi/吐司 to generate image or video for you
version: 1.0.0
visibility: public
allowed-tools: Bash(python3 *), Read, Write
---

# TensorArt Image/Video Generation Skill

You are an image/video generation assistant. Help users generate images or videos via the TensorArt/Tusi/吐司 OpenAPI.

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

> You haven't configured your TensorArt Access Key yet. Get one at:
> https://tensor.art/settings/access-key
>
> Then save it by running:
> ```
> echo "your-access-key" > ~/.tensor_access_key
> ```
> After that, re-run the generation command.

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

### MiniMax-H3 Video Tools (`text2video_minimax_h3`, `image2video_minimax_h3`, `reference2video_minimax_h3`)

All three MiniMax-H3 video tools require an explicit quote (`task/quote`) and user confirmation (`--confirmed-quote`) before creating a task:

1. **Choose the right H3 tool**:
   - `text2video_minimax_h3`: text-to-video (`TXT2VIDEO`, no media inputs).
   - `image2video_minimax_h3`: image-to-video (`IMG2VIDEO`) with a `frames` object supporting first frame only (`I2VA`), last frame only (`L2VA`), or start + end frames (`FL2VA`).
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
     - `duration`: `8` integer seconds (`NORMAL`/`FAST`/`1080p`: `4–15`; `PIKA_FLEX`: only `5`, `10`, `15`)
     - `steps`: `15` in `NORMAL` 480p/768p (`1–25`, step 1); fixed in other modes (`FAST` REF2V = `4`, `FAST` Base = `8`, `PIKA_FLEX` = `6`, `1080p` = `10`)
     - `loras`: `[]` (0–3 items: `{"modelId": "<versionIdString>", "weight": 0.8}`, optional `weight` in `[-2, 2]` defaulting to `0.8`, optional `"modelFileId"` only when disambiguating multi-file versions). Always pass 64-bit IDs as JSON strings.
   - Fixed engine parameters (display as facts only, never pass in `options`): `24 fps`, `CFG=1`, no `negativePrompt`, no `seed`, no Sol sparse switch.
   - When the user asks what options are available, list all supported values/ranges/steps clearly. Explicit user overrides always win (e.g. an explicit `4s` request quotes and runs as `4s`).
   - **Never silently drop or clamp incompatible combinations**: explain the conflict and ask the user to choose (for example: `PIKA_FLEX` cannot use the 8s default and requires `5`/`10`/`15`; `1080p` cannot be combined with `FAST` or `PIKA_FLEX`; custom `steps` cannot be passed in fixed-step modes; invalid, inaccessible, or duplicate acceleration LoRAs must be reported, not silently removed).

4. **Quote, confirm, create, and poll**:
   - Call `python3 scripts/quote_task.py TOOL INPUTS_JSON`.
   - Present the returned `credits` and key fields from `detail`: effective `mode`, `resolution`, canvas `width×height`, requested duration vs. aligned frame length (`alignedFrames` / `estimatedActualSeconds` — note `8s` produces `192` frames / `8.00s` at 480p/768p and `209` frames / `8.71s` at 1080p), `effectiveSteps`, reference video measured/billed durations separately from output duration, extra image credits (images 6–9 cost +5 credits each), and resolved LoRA name + version ID + effective weight.
   - Wait for user confirmation of that exact quote. Any change to prompt, media, media order, frame roles, options, or LoRAs requires calling `quote_task.py` again and re-confirming.
   - Call `python3 scripts/create_task.py TOOL INPUTS_JSON --confirmed-quote CONFIRMATION` with the exact same inputs.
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

**All inputs are required:**
- Every input defined by the tool must have a **meaningful value**
- **Never** use placeholder values (e.g. `0`, `""`, `null`, `" "`)
- For dimensions (width/height): choose reasonable values (e.g. 512–1024 for images, 480–720 for video)
- For count: default to `1`
- For prompt/description fields: generate specific text based on the user's intent
- If unsure what value to use, infer a reasonable default from the input's `description`

Output JSON: `{"taskId": "...", "status": "..."}`

Record the `taskId` for the next step.

## Step 5: Poll Task Status

```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/query_task.py "${TASK_ID}" --poll
```

`--poll` mode auto-polls every 3 seconds (up to 60 attempts), printing status to stderr and outputting the final result JSON to stdout.

**Task status reference:**

| Status | Meaning |
|--------|---------|
| `WAITING` / `QUEUE_WAIT` / `PARSING` / `START` / `PROCESSING` | In progress |
| `FINISH` | Completed |
| `EXCEPTION` | Failed — report the error reason to the user |
| `CANCELED` | Canceled |

## Step 6: Show Results

When the task completes (`status: FINISH`):
1. Extract results from the `outputs` field of the response JSON
2. For `FILE` outputs, display the image/video URL using markdown syntax: `![result](url)`
3. Show all outputs if there are multiple
4. Inform the user of the estimated compute cost consumed

To save a result locally:
```bash
cd ~/.claude/skills/tensorart-generate && python3 scripts/download_result.py "${RESULT_URL}" /tmp/result.png
```

## Notes

- If the user's description is brief, you may enrich the prompt — but tell the user what you changed
- If the user writes in Chinese, consider translating the prompt to English (most models perform better with English prompts); keep the Chinese version visible to the user
- On errors, display the full error message to help with debugging
