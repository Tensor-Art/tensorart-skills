# TensorArt Skills

[English](README.md) | 简体中文

[TensorArt](https://tensor.art) / [TensorHub](https://tensorhub.art) / [吐司 (Tusi)](https://tusi.cn/) 官方 AI Agent 技能包——通过零第三方依赖的 Python 脚本，让你的 AI Agent 直接调用平台生图与生视频能力。

## 简介

**tensorart-skills** 将 AI Agent 与 TensorArt / TensorHub / 吐司 OpenAPI 打通，支持自动查询线上工具目录、校验并上传本地素材、发起只读积分询价、提交生成任务、轮询长视频进度以及下载成品到本地。

- **多 Agent 通用：** 适用于 Claude Code、Codex、Cursor、Windsurf、Gemini CLI 以及所有兼容 `SKILL.md` 规范的 AI Agent。
- **零外部 Python 依赖：** 仅依赖 Python 标准库（要求 `Python 3.8+`）；若本机安装了 `ffprobe` / `ffmpeg`，可在上传前自动检查音视频时长或按需裁剪。
- **三站自动路由：** 根据 Access Key 前缀自动匹配国际站（TensorArt）、TensorHub 或国内站（吐司），各站点算力池严格隔离，无需手动切换域名。

## 已提供技能

| 技能名称 | 说明 |
|----------|------|
| **tensorart-generate** | 查询账号剩余积分、查询线上生图/生视频工具、校验并上传图/视/音素材、动态图像/视频询价与确认建单（MiniMax-H3 视频含社区底模、Qwen-Image 2.1 编辑及社区底模文生图/图生图/多图编辑含 FLUX.2 Klein、`aspectRatio` 与多图 `count`）、可选采样器/调度器微调、任务取消与历史列表查询、查看真实种子/积分/审核状态、长任务轮询及结果下载 |

## 支持的能力与模型

线上目录当前提供 **37 项工具**，涵盖文生图、图像编辑、局部重绘、社区底模自定义工作流与视频生成（随时运行 `list_tools.py` 获取最新线上清单、入参说明与预估积分）：

- **只读社区模型发现（`search_models.py`、`get_model_detail.py`，消耗 0 积分）：** 按站点内容安全与可见性策略检索已发布的社区 Checkpoint、LoRA、Embedding 与 MiniMax-H3 融合底模；查看触发词、作者推荐参数、可用文件 ID（`requiresExplicitFileId`）、兼容 LoRA 家族与推荐工具。
- **只读余额查询（`check_balance.py`，消耗 0 积分）：** 批量生图前随时查询当前 Access Key 对应站点的 `totalAvailableCredits`、`dailyCredits`、`dailyResetAt`、`purchasedCredits` 与 `activityCredits`（余额不足建单返回 HTTP `402`）。
- **文生图：** `Krea 2`（`text2image_krea_2`）、`Qwen-Image 2.1 Turbo`（`text2image_qwen_image_21_turbo`，8 步加速版约 `0.8` 积分）、`Qwen-Image 2.1`、`MiniMax-H3-Image`、`MOSS-Image SFT`、`Nano Banana 2`、`Wan 2.7`、`Z-Image Turbo`、`WAI-Illustrious`、OC 角色与服装设计等。
  - **可选采样器与调度器控制：** 7 个兼容的自托管预设生图工具（`text2image_krea_2`、`text2image_qwen_image_21`、`text2image_qwen_image_21_turbo`、`text2image_moss_image_sft`、`anime_lab_wai_illustrious`、`oc_character_illustration`、`photoreal_studio_z_image`）支持尾部可选 `options` 对象（按家族校验 `sampler`、`scheduler`、`seed`、支持的 `negativePrompt`，以及 `Krea 2` 专属 `modelSamplingShift` 与 `MOSS` 专属 `mossSamplingShift`），不改变积分、保持一步直出。
- **社区底模通用工具（强制先询价）：**
  - **`community_text2image` 与 `community_img2img`：** 按 64 位字符串 `checkpointModelId` 调用任意已发布的社区 Checkpoint（覆盖 `SD 1.5`、`SDXL`、`Illustrious`、`Pony`、`NoobAI`、`KREA_2`、`FLUX.1/2/3`、`Qwen-Image-2.1` 文生图、`MOSS-Image`、`Z-Image`、`Anima` 等），自动按「显式参数 > 作者推荐默认参数 > 家族安全基线」合并默认参数（`defaultsSource`），支持 `0–6` 个同兼容组 LoRA、按家族校验 `sampler`/`scheduler`、预设画幅 `aspectRatio`（`1:1`/`16:9`/`9:16`/`4:3`/`3:4`/`3:2`/`2:3`，图生图另支持 `auto`）或显式 `width`/`height`、单次多图抽卡 `count`（`1–4`，按账号权益与单模型上限校验）、图生图重绘幅度 `denoisingStrength`（`0.1–1.0`，默认 `0.75`），以及**开源进阶控制参数**（`clipSkip`、家族白名单 `sdVae`、`embeddings`、`community_text2image` 专属 `hiresFix`、最多 2 组 `adetailer` 与 `controlnets`）。
  - **`community_image_edit`：** 按 64 位字符串 `checkpointModelId` 调用支持原生指令编辑的社区底模（`Qwen-Image-2.1`、`FLUX.3-Image-Klein` `Distilled`/`Base` 支持 `1–10` 张有序图，以及 `FLUX.2 Klein` `4B`/`9B` `Distilled`/`Base` 支持 `1–3` 张图），支持 `aspectRatio`（`auto` 或显式比例）、`1MP`/`2MP`/`4MP` 像素预算（或显式 `width`/`height`）、单次多图 `count`（支持家族）、自动继承作者推荐默认参数与 `0–6` 个兼容 LoRA。
  - **`community_inpaint`：** 按 64 位字符串 `checkpointModelId` 与源图+蒙版图发起局部重绘（支持 UNet、`FLUX.1`、`KREA_2`、`MOSS-Image` 与 `Qwen-Image-2.1`），仅暴露后端真实生效的 `denoisingStrength` 与 `maskBlur` 控制项并强制询价确认。
- **任务管控与结果元数据（`query_task.py`、`cancel_task.py`、`list_tasks.py`）：** 查询任务返回实际 `credits`、每张产物的 `seed`/`width`/`height`/`mimeType`/`moderationStatus`（`PASSED`/`REVIEWING`/`BLOCKED`）、安全脱敏的 `failCode`/`failMessage` 与起止时间戳；支持取消排队中任务并退回积分（`cancel_task.py`）与分页查看历史任务（`list_tasks.py`，0 积分）。
- **图像编辑与工具：**
  - **`image_edit_qwen_image_21` 与 `image_edit_qwen_image_21_turbo`（强制先询价）：** 支持 `1–10` 张有序参考图（`<image1>`..`<imageN>`）、`1MP`/`2MP`/`4MP` 像素预算（按首图比例与 EXIF 方向折算至 32 像素网格）、自定义 `steps`（`1–60`；标准版默认 `25` 步 `euler`/`simple` 约 `3` 积分，Turbo 版默认 `8` 步 `dpmpp_sde_gpu`/`linear_quadratic` 约 `1.2` 积分）、`cfgScale`（`1–4`）、`22` 采样器 × `8` 调度器，以及 `0–6` 个 `Qwen-Image-2.1` LoRA。
  - 风格迁移、角色换装与画质增强等实用工具。
- **视频生成：**
  - **MiniMax-H3 全模式**（3 个独立工具）：
    - `text2video_minimax_h3` — 文生视频（`TXT2VIDEO`）。
    - `image2video_minimax_h3` — 图生视频（`IMG2VIDEO`），支持单首帧、单尾帧以及首尾帧控制。
    - `reference2video_minimax_h3` — 多模态参考生视频（`REF2VIDEO`），按顺序传入参考图片、视频和音频，并在提示词中通过 `<Picture 1>`、`<Video 1>`、`<Audio 1>` 引用。
  - **其他视频模型：** `Wan 2.2 / 2.5 / 2.7`、`LTX-2.3`、`Live Wallpaper`。

### MiniMax-H3 模式与参数速览

三款 MiniMax-H3 视频工具均固定以 **24 fps** 输出，底层按模型帧网格自动取整（精确帧数与时长以 `quote_task.py` 返回为准）。末尾 `options` 对象为可选项，不传时默认 `mode="NORMAL"`、`resolution="480p"`、`aspectRatio="16:9"`、`duration=8`。

| 档位 / 清晰度 | 时长 | 采样步数（`steps`） | 采样器 / 调度器 | 说明 |
|---------------|------|---------------------|-----------------|------|
| `NORMAL`（`480p` / `768p`） | `4–15s` 整数（默认 `8s`） | `1–25`（默认 `15`） | 可选 5×4（默认 `res_multistep` / `simple`） | 标准质量档，支持自定义 `steps`、`sampler`、`scheduler` 与社区 `checkpointModelId` |
| `FAST`（`480p` / `768p`） | `4–15s` 整数（默认 `8s`） | 固定（参考生 `4`，文生/图生 `8`） | 固定配方（省略不传） | 加速档；不可与 `1080p` 同时开启，自定义 `sampler`/`scheduler` 将被接口拒绝 |
| `PIKA_FLEX`（`480p` / `768p`） | `5–15s` 整数（默认 `8s`） | 固定（`6`） | 固定配方（省略不传） | 不可与 `1080p` 同时开启，自定义 `sampler`/`scheduler` 将被接口拒绝 |
| `1080p`（仅 `NORMAL`） | `4–15s` 整数（默认 `8s`） | 固定（`10`） | 固定配方（省略不传） | `1080p` 高清输出，自定义 `sampler`/`scheduler` 将被接口拒绝；含参考视频时限 1 段视频 + 最多 1 张图，且不支持参考音频 |

- **标准档（`NORMAL`，`480p`/`768p`）可选采样器与调度器（`text2video_minimax_h3`、`image2video_minimax_h3`、`reference2video_minimax_h3` 通用）：**
  - `sampler`（5 项）：`res_multistep`（默认）、`euler`、`dpmpp_2m`、`deis`、`euler_ancestral`
  - `scheduler`（4 项）：`simple`（默认）、`sgm_uniform`、`beta`、`normal`
  - 固定配方档位（`FAST`、`PIKA_FLEX`、`1080p`）锁定内置采样参数，须省略 `sampler` 与 `scheduler`（自定义覆盖将被接口拒绝）。
- **画幅比例：** `9:16`、`2:3`、`3:4`、`1:1`、`4:3`、`3:2`、`16:9`、`21:9`。
- **H3 LoRA：** 通过 `options.loras` 支持 `0–3` 个 MiniMax-H3 LoRA，64 位 `modelId` 须以 JSON 字符串传入（如 `{"modelId": "<versionId>", "weight": 0.8}`，权重范围 `[-2, 2]`）。
- **参考素材限制（`REF2VIDEO`）：** 图片 PNG/JPEG/WEBP ≤ 20 MB，视频 MP4/MOV ≤ 50 MB，音频 MP3/WAV ≤ 20 MB；单段音视频须在 `2–15s` 内，且视频总时长与音频总时长均 ≤ 15s。`480p`/`768p` 最多支持 9 张图、3 段视频、3 段音频（总数 ≤ 12；第 6–9 张图每张加收 5 积分）。

## 安装与 Access Key 配置

通过 Skills CLI 安装技能：

```bash
npx skills add https://github.com/Tensor-Art/tensorart-skills --skill tensorart-generate
```

在 [TensorArt（国际站）](https://tensor.art/settings/access-key)、[TensorHub](https://tensorhub.art/settings/access-key) 或 [吐司 Tusi（国内站）](https://tusi.cn/) 个人设置中创建 Access Key，然后写入本地文件并收紧文件权限：

```bash
echo "your-access-key" > ~/.tensor_access_key
chmod 600 ~/.tensor_access_key
```

### 三站自动路由

脚本会读取 `~/.tensor_access_key` 的前缀，自动切换对应站点的接口与上传路由（各前缀与对应域名和算力池严格绑定，跨站调用将返回 HTTP `403`）：

| Key 前缀 | 对应站点 | OpenAPI 地址 |
|----------|----------|--------------|
| `ak_tensor_` | TensorArt（国际站） | `https://openapi.tensor.art/openworks/v1` |
| `ak_tensorhub_` | TensorHub | `https://api.tensorhub.art/openworks/v1` |
| `ak_tusi_` | 吐司 / Tusi（国内站） | `https://openapi.tusiart.cn/openworks/v1` |

## 快速上手示例

安装并配置好 Access Key 后，直接用自然语言向你的 AI Agent 下达创作指令即可：

1. **文生图与自定义采样参数（`Krea 2`）**
   > “用 `text2image_krea_2` 生成一张 1024×1024 的阳光玻璃温室建筑摄影，`sampler` 用 `dpmpp_2m`、`scheduler` 用 `beta`、`modelSamplingShift` 设为 `1.5`。”

2. **按 ID 指定社区底模文生图 / 图生图（先询价再确认）**
   > “用 `community_text2image` 指定底模 `880925362073133739` 并挂载 LoRA `915468323745963917`（权重 `0.75`），尺寸 `832×1216`、20 步、`dpmpp_2m`/`karras`，先给我询价并确认模型信息再提交。”

3. **Qwen-Image 2.1 多图编辑（先询价再确认）**
   > “用 `image_edit_qwen_image_21` 把 `./portrait.png`（`<image1>`）融合进 `./sunset.jpg`（`<image2>`）的落日光影里，分辨率选 `2MP`、30 步，先给我看准确积分与最终画布尺寸再提交。”

4. **指定档位与清晰度的 MiniMax-H3 视频**
   > “用 MiniMax-H3 生成一条 7 秒 `PIKA_FLEX` 480p 16:9 视频：阳光森林溪流里一只纸船缓缓漂过。先给我询价，等我确认后再提交。”

5. **MiniMax-H3 多模态参考生视频**
   > “用 `reference2video_minimax_h3` 传入 `./hero.png`、`./camera_move.mov` 和 `./bgm.wav`，让 `<Picture 1>` 在发光图书馆里按 `<Video 1>` 的运镜行走并配合 `<Audio 1>` 节奏，先报价再生成。”

## 工作流程

Agent 按以下 5 个步骤协作完成一次生成：

1. **查询工具（`list_tools.py`）** — 拉取线上全部工具的描述、输入参数与预估消耗，向用户推荐最匹配的工具。
2. **准备与上传素材（`upload_file.py` / `prepare_references.py`）** — 校验本地文件头魔数、体积、数量组合（`--single-image` 适用于 `community_img2img` 单图、`--images-only` 适用于 1–10 张编辑图片、`--first-frame`/`--last-frame` 适用于图生视频、默认模式适用于 H3 多模态参考）以及本地时长（存在 `ffprobe` 时），随后通过平台预签名地址上传至平台存储。
3. **询价并确认（`quote_task.py` → `create_task.py --confirmed-quote`）** — **3 个 MiniMax-H3 视频工具、`image_edit_qwen_image_21`、`image_edit_qwen_image_21_turbo`、`community_text2image`、`community_img2img` 与 `community_image_edit` 强制执行。** 先调用只读 `task/quote` 获取精确积分与 `detail`（视频档位、清晰度、帧数、步数及生效 `sampler`/`scheduler` 明细）或 `imageDetail`（已解析底模与文件 ID、默认参数来源 `defaultsSource`、实际宽高、步数、采样/调度器、重绘幅度与已解析 LoRA）；用户明确确认后，使用完全相同的入参与 `confirmation` 标识建单。随时可调用 `check_balance.py`（0 积分）查看每日余额、永久余额与活动算力。
4. **提交并轮询状态（`create_task.py` → `query_task.py --poll`）** — 跟踪任务状态流转（`WAITING` → `PROCESSING` → `FINISH`）。生成 `1080p` 或长视频时建议使用更长轮询窗口（`--max-attempts 150 --interval 5`）；轮询超时（退出码 `2`）代表任务仍在执行，继续查询原 `taskId` 即可，切勿重复建单。
5. **下载结果（`download_result.py`）** — 任务到达 `status: "FINISH"` 时，在 `tool/list` 中声明为 `FILE` 媒体的工具会在 `task/query` 的 `outputs[]` 中返回一个或多个 `{"type": "STRING", "value": "<https-url>"}` 加签地址（例如 `background_remover` 单个声明槽位会按序返回黑白遮罩与透明主体共 2 个 URL）。按序遍历全部返回项，使用 `download_result.py` 保存到本地并展示扣费明细。

## 项目结构

```text
tensorart-skills/
├── README.md
├── README_CN.md
├── LICENSE
├── skills/
│   └── tensorart-generate/
│       ├── SKILL.md
│       └── scripts/
│           ├── _api.py                  # Access Key 读取、三站自动路由与 HTTP 请求封装
│           ├── check_balance.py         # 查询当前站点只读算力余额（每日/永久/活动余额拆分）
│           ├── search_models.py         # 按站点安全策略检索已发布社区模型（只读，0 积分）
│           ├── get_model_detail.py      # 查询模型脱敏元数据、触发词、推荐参数与文件摘要
│           ├── list_tools.py            # 获取线上可用工具与参数定义
│           ├── upload_file.py           # 上传单个本地文件至平台存储
│           ├── prepare_references.py    # 校验并上传 H3 参考素材（图/视/音）或首尾帧图片
│           ├── quote_task.py            # 调用只读询价接口获取积分明细与确认标识
│           ├── create_task.py           # 提交生成任务（支持 --confirmed-quote）
│           ├── query_task.py            # 单次查单或轮询任务直至终态
│           ├── cancel_task.py           # 取消排队中任务并退回积分（幂等）
│           ├── list_tasks.py            # 分页查询历史 OpenAPI/Skill 任务（0 积分）
│           └── download_result.py       # 下载生成的图片或视频到本地
└── tests/
    └── test_h3_scripts.py               # H3 素材校验、询价与轮询脚本单元测试
```

## 脚本命令参考

<details>
<summary>点击展开命令行脚本用法与测试命令</summary>

**运行前提：** `Python 3.8+`（仅需标准库）、已配置 `~/.tensor_access_key`（建议 `chmod 600`）；本机若安装 `ffprobe` / `ffmpeg`，可自动进行本地音视频时长校验与裁剪。

```bash
# 0. 查询当前 Access Key 对应站点的剩余算力（只读，消耗 0 积分）
python3 skills/tensorart-generate/scripts/check_balance.py

# 1. 查询线上全部可用工具
python3 skills/tensorart-generate/scripts/list_tools.py

# 2. 上传单个本地文件至平台存储
python3 skills/tensorart-generate/scripts/upload_file.py /path/to/image.png

# 3a. 为 reference2video_minimax_h3 按序校验并上传多模态参考素材
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --resolution 480p ./character.png ./motion.mov ./theme.wav

# 3b. 为 image2video_minimax_h3 上传首帧和/或尾帧
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --first-frame ./start.png --last-frame ./end.png

# 3c. 为 image_edit_qwen_image_21 / _turbo 或 community_image_edit 按序校验并上传 1–10 张编辑图片
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --images-only ./portrait.png ./lighting_ref.jpg

# 3d. 为 community_img2img 校验并上传单张底图（输出 {url, mimeType} 对象）
python3 skills/tensorart-generate/scripts/prepare_references.py \
  --single-image ./source.png

# 4a. 为 MiniMax-H3 发起只读询价（标准 NORMAL 档可自定义 sampler/scheduler；固定配方档位须省略；消耗 0 积分）
python3 skills/tensorart-generate/scripts/quote_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]'

python3 skills/tensorart-generate/scripts/quote_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A paper boat drifting down a sunlit stream"},{"type":"OBJECT","value":{"mode":"PIKA_FLEX","resolution":"480p","aspectRatio":"16:9","duration":7}}]'

# 4b. 为 image_edit_qwen_image_21 发起只读询价（消耗 0 积分）
python3 skills/tensorart-generate/scripts/quote_task.py \
  "image_edit_qwen_image_21" \
  '[{"type":"STRING","value":"Blend <image1> into the sunset lighting of <image2>"},{"type":"ARRAY","value":[{"url":"<URL1>","mimeType":"image/png"},{"url":"<URL2>","mimeType":"image/jpeg"}]},{"type":"OBJECT","value":{"resolution":"1MP","steps":25,"sampler":"euler","scheduler":"simple"}}]'

# 4c. 为 community_text2image 指定社区底模 ID 发起只读询价（消耗 0 积分）
python3 skills/tensorart-generate/scripts/quote_task.py \
  "community_text2image" \
  '[{"type":"STRING","value":"A serene lantern courtyard in rain"},{"type":"STRING","value":"880925362073133739"},{"type":"OBJECT","value":{"width":832,"height":1216,"steps":20,"sampler":"dpmpp_2m","scheduler":"karras","loras":[{"modelId":"915468323745963917","weight":0.75}]}}]'

# 4d. 为 community_image_edit 指定社区编辑底模 ID 发起只读询价（消耗 0 积分）
python3 skills/tensorart-generate/scripts/quote_task.py \
  "community_image_edit" \
  '[{"type":"STRING","value":"Restyle <image1> with warm golden hour lighting"},{"type":"STRING","value":"1050163044371438618"},{"type":"ARRAY","value":[{"url":"<URL1>","mimeType":"image/png"}]},{"type":"OBJECT","value":{"resolution":"1MP"}}]'

# 5a. 携带 quote_task.py 返回的确认标识与完全一致的入参提交动态询价任务
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2video_minimax_h3" \
  '[{"type":"STRING","value":"A glowing paper lantern drifting over a quiet lake at dusk"},{"type":"OBJECT","value":{"mode":"NORMAL","resolution":"480p","aspectRatio":"16:9","duration":8,"steps":15,"sampler":"deis","scheduler":"beta"}}]' \
  --confirmed-quote "<CONFIRMATION_TOKEN>"

# 5b. 提交支持可选采样参数的预设生图工具（免询价一步直出）
python3 skills/tensorart-generate/scripts/create_task.py \
  "text2image_krea_2" \
  '[{"type":"STRING","value":"A sunlit architectural glass greenhouse"},{"type":"INTEGER","value":1024},{"type":"INTEGER","value":1024},{"type":"OBJECT","value":{"sampler":"dpmpp_2m","scheduler":"beta","modelSamplingShift":1.5}}]'

# 6. 查询任务状态（单次查询、默认轮询或 1080p/长视频加长轮询）
python3 skills/tensorart-generate/scripts/query_task.py <taskId>
python3 skills/tensorart-generate/scripts/query_task.py <taskId> --poll
python3 skills/tensorart-generate/scripts/query_task.py <taskId> --poll --max-attempts 150 --interval 5

# 7. 下载生成的图片或视频
python3 skills/tensorart-generate/scripts/download_result.py "<resultUrl>" ./output.mp4

# 8. 运行单元测试
python3 -m unittest discover -s tests -v
```

</details>

## 参与贡献

1. 在 `skills/` 目录下创建新的技能目录
2. 添加对应的 `SKILL.md` 与 `scripts/` 脚本目录
3. 在 `tests/` 下补充单元测试，并同步更新 `README.md` 与 `README_CN.md` 中的技能列表

## 开源协议

[MIT](LICENSE) © 2026 [Tensor-Art](https://github.com/Tensor-Art)
