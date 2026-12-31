"""MiniMax-H3 Skill 脚本离线单元测试（兼容 Python 3.9+，不发起真实网络请求）。"""

from __future__ import annotations

import ast
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "tensorart-generate" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _api  # noqa: E402
import check_balance  # noqa: E402
import create_task  # noqa: E402
import prepare_references  # noqa: E402
import query_task  # noqa: E402
import quote_task  # noqa: E402
import upload_file  # noqa: E402


def _write_bytes(directory: Path, name: str, data: bytes) -> Path:
    path = directory / name
    path.write_bytes(data)
    return path


class TestUploadMimeTable(unittest.TestCase):
    def test_deterministic_mime_mapping(self) -> None:
        cases = {
            "a.png": "image/png",
            "A.PNG": "image/png",
            "b.jpg": "image/jpeg",
            "b.JPEG": "image/jpeg",
            "c.webp": "image/webp",
            "d.mp4": "video/mp4",
            "e.mov": "video/quicktime",
            "E.MOV": "video/quicktime",
            "f.mp3": "audio/mpeg",
            "g.wav": "audio/wav",
            "G.WAV": "audio/wav",
        }
        for filename, expected in cases.items():
            self.assertEqual(upload_file.content_type_for_filename(filename), expected)


class TestPrepareReferences(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.png = _write_bytes(self.tmp, "person.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
        self.jpg = _write_bytes(self.tmp, "scene.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 32)
        self.webp = _write_bytes(self.tmp, "prop.webp", b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 32)
        self.mp4 = _write_bytes(self.tmp, "motion.mp4", b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isommp41")
        self.mov = _write_bytes(self.tmp, "camera.mov", b"\x00\x00\x00\x14ftypqt  \x00\x00\x02\x00qt  ")
        self.wav = _write_bytes(self.tmp, "voice.wav", b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 16)
        self.mp3_id3 = _write_bytes(self.tmp, "bgm.mp3", b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\x00" * 16)
        self.mp3_sync = _write_bytes(self.tmp, "raw.mp3", b"\xff\xfb\x90\x00" + b"\x00" * 16)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_detect_all_supported_magic_bytes(self) -> None:
        self.assertEqual(prepare_references.detect_media_type(self.png), ("png", "image/png", "image"))
        self.assertEqual(prepare_references.detect_media_type(self.jpg), ("jpg", "image/jpeg", "image"))
        self.assertEqual(prepare_references.detect_media_type(self.webp), ("webp", "image/webp", "image"))
        self.assertEqual(prepare_references.detect_media_type(self.mp4), ("mp4", "video/mp4", "video"))
        self.assertEqual(prepare_references.detect_media_type(self.mov), ("mov", "video/quicktime", "video"))
        self.assertEqual(prepare_references.detect_media_type(self.wav), ("wav", "audio/wav", "audio"))
        self.assertEqual(prepare_references.detect_media_type(self.mp3_id3), ("mp3", "audio/mpeg", "audio"))
        self.assertEqual(prepare_references.detect_media_type(self.mp3_sync), ("mp3", "audio/mpeg", "audio"))

    def test_reject_spoofed_or_empty_file(self) -> None:
        fake = _write_bytes(self.tmp, "fake.png", b"not actually a png")
        empty = _write_bytes(self.tmp, "empty.png", b"")
        with self.assertRaises(ValueError):
            prepare_references.detect_media_type(fake)
        with self.assertRaises(ValueError):
            prepare_references.detect_media_type(empty)

    def test_order_unique_names_and_explicit_content_type(self) -> None:
        uploaded_calls: list[tuple[Path, str, str | None]] = []

        def fake_upload(path: Path, filename: str, content_type: str | None = None) -> dict:
            uploaded_calls.append((path, filename, content_type))
            return {"displayUrl": f"https://workspace.tusiassets.com/workspace/{filename}"}

        res = prepare_references.prepare(
            [self.png, self.png, self.mov, self.wav],
            probe_fn=lambda _: 5.0,
            upload_fn=fake_upload,
        )
        self.assertEqual(len(res), 4)
        self.assertEqual([item["mimeType"] for item in res], ["image/png", "image/png", "video/quicktime", "audio/wav"])
        # 同名重复图片也必须使用不同的上传对象名
        self.assertNotEqual(res[0]["url"], res[1]["url"])
        self.assertEqual([c[2] for c in uploaded_calls], ["image/png", "image/png", "video/quicktime", "audio/wav"])

    def test_reject_invalid_combos_and_durations(self) -> None:
        # 仅音频无图无视频
        with self.assertRaises(ValueError):
            prepare_references.prepare([self.wav], probe_fn=lambda _: 4.0)
        # 1080p 带视频禁止音频
        with self.assertRaises(ValueError):
            prepare_references.prepare([self.png, self.mp4, self.wav], resolution="1080p", probe_fn=lambda _: 4.0)
        # 1080p 带视频最多 1 图
        with self.assertRaises(ValueError):
            prepare_references.prepare([self.png, self.jpg, self.mp4], resolution="1080p", probe_fn=lambda _: 4.0)
        # 单段视频超过 15 秒
        with self.assertRaises(ValueError):
            prepare_references.prepare([self.mp4], probe_fn=lambda _: 16.0)
        # 多段视频总时长超过 15 秒
        with self.assertRaises(ValueError):
            prepare_references.prepare([self.mp4, self.mov], probe_fn=lambda _: 8.0)

    def test_prepare_frames_for_i2v(self) -> None:
        def fake_upload(path: Path, filename: str, content_type: str | None = None) -> dict:
            return {"displayUrl": f"https://workspace.tusiassets.com/workspace/{filename}"}

        # 仅尾帧
        last_only = prepare_references.prepare_frames(last_frame=self.webp, upload_fn=fake_upload)
        self.assertEqual(list(last_only.keys()), ["lastFrame"])
        self.assertEqual(last_only["lastFrame"]["mimeType"], "image/webp")

        # 首尾双帧
        both = prepare_references.prepare_frames(first_frame=self.png, last_frame=self.jpg, upload_fn=fake_upload)
        self.assertEqual(set(both.keys()), {"firstFrame", "lastFrame"})

        # 首尾帧拒绝非图片
        with self.assertRaises(ValueError):
            prepare_references.prepare_frames(first_frame=self.mp4, upload_fn=fake_upload)

    def test_prepare_images_only_for_qwen_edit(self) -> None:
        calls: list[tuple[Path, str, str | None]] = []

        def fake_upload(path: Path, filename: str, content_type: str | None = None) -> dict:
            calls.append((path, filename, content_type))
            return {"displayUrl": f"https://workspace.tusiassets.com/workspace/{filename}"}

        # 1–10 张合法图片按原序上传且同名使用不同对象名
        res = prepare_references.prepare_images_only(
            [self.png, self.jpg, self.webp, self.png],
            upload_fn=fake_upload,
        )
        self.assertEqual(len(res), 4)
        self.assertEqual([item["mimeType"] for item in res], ["image/png", "image/jpeg", "image/webp", "image/png"])
        self.assertNotEqual(res[0]["url"], res[3]["url"])
        self.assertEqual([c[2] for c in calls], ["image/png", "image/jpeg", "image/webp", "image/png"])

        # 0 张或 11 张图片拒绝
        with self.assertRaises(ValueError):
            prepare_references.prepare_images_only([], upload_fn=fake_upload)
        with self.assertRaises(ValueError):
            prepare_references.prepare_images_only([self.png] * 11, upload_fn=fake_upload)

        # 拒绝视频和音频
        with self.assertRaises(ValueError):
            prepare_references.prepare_images_only([self.png, self.mp4], upload_fn=fake_upload)
        with self.assertRaises(ValueError):
            prepare_references.prepare_images_only([self.wav], upload_fn=fake_upload)

        # CLI 冲突标志组合拒绝
        with self.assertRaises(SystemExit) as exit_ctx:
            prepare_references.main(["--images-only", "--resolution", "480p", str(self.png)])
        self.assertEqual(exit_ctx.exception.code, 1)
        with self.assertRaises(SystemExit) as exit_ctx:
            prepare_references.main(["--images-only", "--first-frame", str(self.png), str(self.jpg)])
        self.assertEqual(exit_ctx.exception.code, 1)

    def test_prepare_single_image_for_community_img2img(self) -> None:
        calls: list[tuple[Path, str, str | None]] = []

        def fake_upload(path: Path, filename: str, content_type: str | None = None) -> dict:
            calls.append((path, filename, content_type))
            return {"displayUrl": f"https://workspace.tusiassets.com/workspace/{filename}"}

        out = prepare_references.prepare_single_image(self.webp, upload_fn=fake_upload)
        self.assertEqual(out["mimeType"], "image/webp")
        self.assertTrue(out["url"].endswith(".webp"))
        self.assertEqual(calls[0][2], "image/webp")

        # 拒绝非图片
        with self.assertRaises(ValueError):
            prepare_references.prepare_single_image(self.mp4, upload_fn=fake_upload)
        with self.assertRaises(ValueError):
            prepare_references.prepare_single_image(self.wav, upload_fn=fake_upload)

        # CLI 仅接受精确 1 张图，且拒绝冲突标志
        for bad_argv in (
            ["--single-image"],
            ["--single-image", str(self.png), str(self.jpg)],
            ["--single-image", "--images-only", str(self.png)],
            ["--single-image", "--resolution", "480p", str(self.png)],
        ):
            with self.assertRaises(SystemExit) as exit_ctx:
                prepare_references.main(bad_argv)
            self.assertEqual(exit_ctx.exception.code, 1)


class TestPublicDocsHygiene(unittest.TestCase):
    def test_docs_reference_36_tools_and_zero_internal_leaks(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel in ("README.md", "README_CN.md", "skills/tensorart-generate/SKILL.md"):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertIn("community_text2image", text)
            self.assertIn("community_img2img", text)
            self.assertIn("community_image_edit", text)
            self.assertIn("check_balance.py", text)
            self.assertIn("text2image_qwen_image_21_turbo", text)
            self.assertIn("image_edit_qwen_image_21_turbo", text)
            self.assertIn("background_remover", text)
            self.assertIn("STRING", text)
            self.assertIn("TensorHub", text)
            self.assertIn("activityCredits", text)
            self.assertIn("ak_tensorhub_", text)
            self.assertIn("https://api.tensorhub.art/openworks/v1", text)
            for forbidden in ("Aliyun OSS", "阿里云 OSS", "Cloudflare R2", "echo.tech", "qiandao", "rancher", "ak_tusi_", "ak_tensor_", "ak_tensorhub_"):
                if forbidden in ("ak_tusi_", "ak_tensor_", "ak_tensorhub_"):
                    # 仅允许文档前缀表里出现前缀标识，严禁出现真实长 Key
                    self.assertNotRegex(text, r"ak_(?:tusi|tensor|tensorhub)_[A-Za-z0-9_-]{12,}")
                else:
                    self.assertNotIn(forbidden, text, f"{rel} 不应包含敏感或云厂商字样: {forbidden}")
        self.assertIn("37 generation tools", (root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("37 项工具", (root / "README_CN.md").read_text(encoding="utf-8"))
        self.assertIn("community_inpaint", (root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("search_models.py", (root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("get_model_detail.py", (root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("TensorHub", (root / "skills/tensorart-generate/SKILL.md").read_text(encoding="utf-8").splitlines()[2])

    def test_docs_cover_h3_sampler_scheduler_and_fixed_recipes(self) -> None:
        root = Path(__file__).resolve().parents[1]
        samplers = ("res_multistep", "euler", "dpmpp_2m", "deis", "euler_ancestral")
        schedulers = ("simple", "sgm_uniform", "beta", "normal")
        h3_tools = ("text2video_minimax_h3", "image2video_minimax_h3", "reference2video_minimax_h3")
        for rel in ("README.md", "README_CN.md", "skills/tensorart-generate/SKILL.md"):
            text = (root / rel).read_text(encoding="utf-8")
            for token in (*samplers, *schedulers, *h3_tools, "FAST", "PIKA_FLEX", "1080p"):
                self.assertIn(token, text, f"{rel} 缺少 H3 采样/固定配方文档项: {token}")
            for internal in ("SelfLift", "MINIMAX_H3_COMFY"):
                self.assertNotIn(internal, text, f"{rel} 不应包含内部术语: {internal}")


class TestQuoteAndQueryScripts(unittest.TestCase):
    def test_flex_quote_and_creation_keep_duration(self) -> None:
        """报价和确认建单必须保留 Flex 时长，省略时由服务端提供默认值。"""
        tool = "text2video_minimax_h3"
        for duration in (None, 7, 14):
            options = {"mode": "PIKA_FLEX"}
            if duration is not None:
                options["duration"] = duration
            inputs = [{"type": "STRING", "value": "hi"}, {"type": "OBJECT", "value": options}]
            payload = {"toolName": tool, "inputs": json.loads(json.dumps(inputs))}
            post = Mock(return_value={"code": 0, "data": {"credits": 12, "confirmation": "abc"}})
            quote = quote_task.quote_task(tool, inputs, post_fn=post)
            post.assert_called_once_with("task/quote", payload)
            with patch.object(create_task, "api_post") as create, patch("builtins.print"):
                create.return_value = {"code": 0, "data": {"task": {"id": "123", "status": "WAITING"}}}
                create_task.main([tool, json.dumps(inputs), "--confirmed-quote", quote["confirmation"]])
                create.assert_called_once_with("task", {**payload, "confirmedQuote": "abc"})

    def test_quote_passthrough_error_and_detail(self) -> None:
        with self.assertRaises(RuntimeError) as ctx:
            quote_task.quote_task(
                "text2video_minimax_h3",
                [],
                post_fn=lambda path, body: {"code": "10001", "message": "PIKA_FLEX options.duration must be an integer between 5 and 15 seconds, got 4"},
            )
        self.assertIn("PIKA_FLEX", str(ctx.exception))

        ok = quote_task.quote_task(
            "text2video_minimax_h3",
            [{"type": "STRING", "value": "hi"}],
            post_fn=lambda path, body: {
                "code": 0,
                "data": {"credits": 20, "confirmation": "abc", "detail": {"mode": "NORMAL", "alignedFrames": 192}},
            },
        )
        self.assertEqual(ok["detail"]["alignedFrames"], 192)

        img_quote = quote_task.quote_task(
            "image_edit_qwen_image_21",
            [{"type": "STRING", "value": "edit <image1>"}],
            post_fn=lambda path, body: {
                "code": 0,
                "data": {
                    "credits": 3.0,
                    "confirmation": "img-conf-sha256",
                    "imageDetail": {
                        "taskType": "IMAGE_EDIT",
                        "baseModelFamily": "Qwen-Image-2.1",
                        "width": 1440,
                        "height": 704,
                        "steps": 25,
                    },
                },
            },
        )
        self.assertEqual(img_quote["imageDetail"]["width"], 1440)
        self.assertEqual(img_quote["imageDetail"]["height"], 704)
        self.assertEqual(img_quote["confirmation"], "img-conf-sha256")

        turbo_quote = quote_task.quote_task(
            "image_edit_qwen_image_21_turbo",
            [{"type": "STRING", "value": "edit <image1>"}],
            post_fn=lambda path, body: {
                "code": 0,
                "data": {
                    "credits": 1.2,
                    "confirmation": "turbo-conf-sha256",
                    "imageDetail": {
                        "taskType": "IMAGE_EDIT",
                        "baseModelFamily": "Qwen-Image-2.1",
                        "steps": 8,
                        "sampler": "dpmpp_sde_gpu",
                        "scheduler": "linear_quadratic",
                        "defaultsSource": "model_suggest",
                    },
                },
            },
        )
        self.assertEqual(turbo_quote["credits"], 1.2)
        self.assertEqual(turbo_quote["imageDetail"]["steps"], 8)
        self.assertEqual(turbo_quote["imageDetail"]["sampler"], "dpmpp_sde_gpu")
        self.assertEqual(turbo_quote["imageDetail"]["defaultsSource"], "model_suggest")

    def test_h3_sampler_scheduler_quote_and_create_passthrough(self) -> None:
        """H3 三款视频工具须原样透传 5×4 标准采样器/调度器入参及返回明细，并透传固定配方/非法值报错。"""
        cases = (
            ("text2video_minimax_h3", [{"type": "STRING", "value": "lantern over lake"}], "res_multistep", "simple"),
            (
                "image2video_minimax_h3",
                [
                    {"type": "STRING", "value": "gentle breeze"},
                    {"type": "OBJECT", "value": {"firstFrame": {"url": "https://example.test/a.png", "mimeType": "image/png"}}},
                ],
                "euler",
                "sgm_uniform",
            ),
            (
                "reference2video_minimax_h3",
                [
                    {"type": "STRING", "value": "<Picture 1> walking"},
                    {"type": "ARRAY", "value": [{"url": "https://example.test/a.png", "mimeType": "image/png"}]},
                ],
                "dpmpp_2m",
                "normal",
            ),
            ("text2video_minimax_h3", [{"type": "STRING", "value": "rainy neon street"}], "deis", "beta"),
            ("text2video_minimax_h3", [{"type": "STRING", "value": "clouds over ridge"}], "euler_ancestral", "simple"),
        )
        for tool, base_inputs, sampler, scheduler in cases:
            options = {
                "mode": "NORMAL",
                "resolution": "480p",
                "aspectRatio": "16:9",
                "duration": 8,
                "steps": 15,
                "sampler": sampler,
                "scheduler": scheduler,
            }
            inputs = [*base_inputs, {"type": "OBJECT", "value": options}]
            expected_payload = {"toolName": tool, "inputs": json.loads(json.dumps(inputs))}
            post = Mock(
                return_value={
                    "code": 0,
                    "data": {
                        "credits": 15.2,
                        "confirmation": f"conf-{sampler}-{scheduler}",
                        "detail": {
                            "mode": "NORMAL",
                            "resolution": "480p",
                            "width": 832,
                            "height": 480,
                            "requestedDurationSeconds": 8,
                            "effectiveSteps": 15,
                            "sampler": sampler,
                            "scheduler": scheduler,
                        },
                    },
                }
            )
            quote = quote_task.quote_task(tool, inputs, post_fn=post)
            post.assert_called_once_with("task/quote", expected_payload)
            self.assertEqual(quote["detail"]["sampler"], sampler)
            self.assertEqual(quote["detail"]["scheduler"], scheduler)

            with patch.object(create_task, "api_post") as mock_create, patch("builtins.print"):
                mock_create.return_value = {"code": 0, "data": {"task": {"id": "701", "status": "WAITING"}}}
                create_task.main([tool, json.dumps(inputs), "--confirmed-quote", quote["confirmation"]])
                mock_create.assert_called_once_with(
                    "task",
                    {**expected_payload, "confirmedQuote": f"conf-{sampler}-{scheduler}"},
                )

        # 固定配方档位或白名单外采样器/调度器由服务端拒绝时须原样透传报错
        for err_msg in (
            "FAST mode does not allow custom options.sampler/options.scheduler",
            "PIKA_FLEX mode does not allow custom options.sampler/options.scheduler",
            "1080p mode does not allow custom options.sampler/options.scheduler",
            "unsupported options.sampler: er_sde",
        ):
            with self.assertRaises(RuntimeError) as err_ctx:
                quote_task.quote_task(
                    "text2video_minimax_h3",
                    [{"type": "STRING", "value": "hi"}, {"type": "OBJECT", "value": {"sampler": "er_sde"}}],
                    post_fn=lambda path, body, msg=err_msg: {"code": "10001", "message": msg},
                )
            self.assertIn(err_msg, str(err_ctx.exception))

    def test_quote_summary_formatting_and_cli_raw_json_passthrough(self) -> None:
        """quote_task 摘要在存在 sampler/scheduler 时展示、固定配方缺省时省略，且 stdout 严格保持原始 JSON。"""
        standard_quote = {
            "credits": 15.2,
            "confirmation": "conf-std",
            "detail": {
                "mode": "NORMAL",
                "resolution": "480p",
                "width": 832,
                "height": 480,
                "requestedDurationSeconds": 8,
                "alignedFrames": 192,
                "effectiveSteps": 15,
                "sampler": "deis",
                "scheduler": "beta",
            },
        }
        std_summary = quote_task.format_quote_summary(standard_quote)
        for expected in ("credits=15.2", "mode=NORMAL", "resolution=480p", "832x480", "duration=8s", "steps=15", "sampler=deis", "scheduler=beta"):
            self.assertIn(expected, std_summary)

        fixed_quote = {
            "credits": 12.0,
            "confirmation": "conf-flex",
            "detail": {
                "mode": "PIKA_FLEX",
                "resolution": "480p",
                "width": 832,
                "height": 480,
                "requestedDurationSeconds": 7,
                "effectiveSteps": 6,
            },
        }
        fixed_summary = quote_task.format_quote_summary(fixed_quote)
        self.assertIn("mode=PIKA_FLEX", fixed_summary)
        self.assertIn("steps=6", fixed_summary)
        self.assertNotIn("sampler=", fixed_summary)
        self.assertNotIn("scheduler=", fixed_summary)

        image_quote = {
            "credits": 1.2,
            "confirmation": "conf-img",
            "imageDetail": {
                "baseModelFamily": "Qwen-Image-2.1",
                "width": 1024,
                "height": 1024,
                "steps": 8,
                "sampler": "dpmpp_sde_gpu",
                "scheduler": "linear_quadratic",
                "defaultsSource": "model_suggest",
            },
        }
        img_summary = quote_task.format_quote_summary(image_quote)
        for expected in ("credits=1.2", "family=Qwen-Image-2.1", "1024x1024", "steps=8", "sampler=dpmpp_sde_gpu", "scheduler=linear_quadratic", "defaultsSource=model_suggest"):
            self.assertIn(expected, img_summary)

        # CLI main() 验证：stdout 保持完整 JSON 透传，stderr 输出含 sampler/scheduler 的摘要行
        inputs = [
            {"type": "STRING", "value": "A glowing lantern"},
            {"type": "OBJECT", "value": {"mode": "NORMAL", "resolution": "480p", "sampler": "deis", "scheduler": "beta"}},
        ]
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        with patch.object(quote_task, "api_post", return_value={"code": 0, "data": standard_quote}), redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            quote_task.main(["text2video_minimax_h3", json.dumps(inputs)])
        parsed_stdout = json.loads(stdout_buf.getvalue())
        self.assertEqual(parsed_stdout, standard_quote)
        self.assertIn("sampler=deis", stderr_buf.getvalue())
        self.assertIn("scheduler=beta", stderr_buf.getvalue())

        # 固定配方经 CLI main() 时 stdout 仍为原始 JSON，stderr 摘要不展示空 sampler/scheduler
        flex_inputs = [
            {"type": "STRING", "value": "A paper boat"},
            {"type": "OBJECT", "value": {"mode": "PIKA_FLEX", "resolution": "480p", "duration": 7}},
        ]
        flex_stdout = io.StringIO()
        flex_stderr = io.StringIO()
        with patch.object(quote_task, "api_post", return_value={"code": 0, "data": fixed_quote}), redirect_stdout(flex_stdout), redirect_stderr(flex_stderr):
            quote_task.main(["text2video_minimax_h3", json.dumps(flex_inputs)])
        self.assertEqual(json.loads(flex_stdout.getvalue()), fixed_quote)
        self.assertIn("mode=PIKA_FLEX", flex_stderr.getvalue())
        self.assertNotIn("sampler=", flex_stderr.getvalue())
        self.assertNotIn("scheduler=", flex_stderr.getvalue())

    def test_query_task_args_and_empty_result(self) -> None:
        parsed = query_task.parse_args(["12345", "--poll", "--max-attempts", "150", "--interval", "5"])
        self.assertTrue(parsed.poll)
        self.assertEqual(parsed.max_attempts, 150)
        self.assertEqual(parsed.interval, 5.0)

        with self.assertRaises(RuntimeError):
            query_task.query_once("12345", post_fn=lambda path, body: {"code": "0", "data": {"tasks": []}})


class TestClientCompatibilityAndOutputs(unittest.TestCase):
    def test_python38_annotations_and_cli_startup(self) -> None:
        """含联合类型注解的脚本必须启用 __future__.annotations，且当前解释器下所有脚本可无导入错误启动。"""
        for py_file in sorted(SCRIPTS_DIR.glob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            has_future_annotations = any(
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
                and any(alias.name == "annotations" for alias in node.names)
                for node in tree.body
            )
            uses_bitor_annotation = False
            for node in ast.walk(tree):
                ann_nodes = []
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.returns is not None:
                        ann_nodes.append(node.returns)
                    for arg in list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs):
                        if arg.annotation is not None:
                            ann_nodes.append(arg.annotation)
                    if node.args.vararg and node.args.vararg.annotation is not None:
                        ann_nodes.append(node.args.vararg.annotation)
                    if node.args.kwarg and node.args.kwarg.annotation is not None:
                        ann_nodes.append(node.args.kwarg.annotation)
                elif isinstance(node, ast.AnnAssign):
                    ann_nodes.append(node.annotation)
                for ann in ann_nodes:
                    if any(isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr) for sub in ast.walk(ann)):
                        uses_bitor_annotation = True
                        break
                if uses_bitor_annotation:
                    break
            if uses_bitor_annotation:
                self.assertTrue(
                    has_future_annotations,
                    f"{py_file.name} 使用了 | 联合类型注解但缺少 from __future__ import annotations",
                )

        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home, "PATH": os.defpath}
            probe = subprocess.run(
                [sys.executable, "-I", "-B", "-c", 'import sys; sys.path.insert(0, sys.argv[1]); import _api; print("IMPORT_OK")', str(SCRIPTS_DIR)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(probe.returncode, 0, probe.stderr)
            self.assertIn("IMPORT_OK", probe.stdout)

            for script_name in ("check_balance.py", "create_task.py", "quote_task.py", "query_task.py", "upload_file.py", "download_result.py"):
                cli = subprocess.run(
                    [sys.executable, "-I", "-B", str(SCRIPTS_DIR / script_name)],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotIn("TypeError", cli.stderr, f"{script_name} 不应在导入期触发 TypeError: {cli.stderr}")
                self.assertNotIn("SyntaxError", cli.stderr, f"{script_name} 不应触发 SyntaxError: {cli.stderr}")
                self.assertNotEqual(cli.returncode, 0, f"{script_name} 无参调用应正常提示用法后退出")

    def test_api_post_sends_explicit_user_agent(self) -> None:
        """api_post 必须显式携带 TensorArt-Skills User-Agent，避免默认 urllib 头被上游拦截。"""
        captured = {}

        class _FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self) -> bytes:
                return json.dumps({"code": "0", "data": {"tools": []}}).encode("utf-8")

        def fake_urlopen(req):
            captured["req"] = req
            return _FakeResp()

        with patch.object(_api, "urlopen", side_effect=fake_urlopen):
            res = _api.api_post("tool/list", {}, access_key="ak_tensor_dummy")
        self.assertEqual(res["code"], "0")
        req = captured["req"]
        self.assertEqual(req.get_header("User-agent", "").startswith("TensorArt-Skills/"), True)
        self.assertEqual(req.get_header("Content-type"), "application/json")
        self.assertEqual(req.get_header("Echo-access-key"), "ak_tensor_dummy")

    def test_three_site_prefix_routing_never_confuses_tensorhub(self) -> None:
        """ak_tensorhub_ 必须精确路由到 api.tensorhub.art，绝不能误命中 ak_tensor_。"""
        self.assertEqual(
            _api._get_base_url("ak_tensorhub_sample123"),
            "https://api.tensorhub.art/openworks/v1",
        )
        self.assertEqual(
            _api._get_base_url("ak_tensor_sample123"),
            "https://openapi.tensor.art/openworks/v1",
        )
        self.assertEqual(
            _api._get_base_url("ak_tusi_sample123"),
            "https://openapi.tusiart.cn/openworks/v1",
        )
        # 无下划线旧式前缀不应误匹配新站点，回退默认站
        self.assertEqual(
            _api._get_base_url("ak_unknown_sample"),
            "https://openapi.tensor.art/openworks/v1",
        )

        captured = {}

        class _FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self) -> bytes:
                return json.dumps({
                    "code": 0,
                    "data": {
                        "site": "tensorhub",
                        "totalAvailableCredits": 95.5,
                        "dailyCredits": 45.5,
                        "dailyResetAt": 1799000000,
                        "purchasedCredits": 50.0,
                    },
                }).encode("utf-8")

        def fake_urlopen(req):
            captured["url"] = req.full_url
            captured["key"] = req.get_header("Echo-access-key")
            return _FakeResp()

        with patch.object(_api, "urlopen", side_effect=fake_urlopen):
            res = _api.api_post("account/balance", {}, access_key="ak_tensorhub_dummy")
        self.assertEqual(captured["url"], "https://api.tensorhub.art/openworks/v1/account/balance")
        self.assertEqual(captured["key"], "ak_tensorhub_dummy")
        self.assertEqual(res["data"]["site"], "tensorhub")

    def test_query_task_preserves_string_urls_and_multi_outputs(self) -> None:
        """query_once 须完整透传终态 STRING URL 媒体结果及单槽位多输出（如 background_remover）。"""
        bg_task = query_task.query_once(
            "999001",
            post_fn=lambda path, body: {
                "code": "0",
                "data": {
                    "tasks": [
                        {
                            "id": "999001",
                            "status": "FINISH",
                            "outputs": [
                                {"type": "STRING", "value": "https://example.test/media/mask.png"},
                                {"type": "STRING", "value": "https://example.test/media/subject.png"},
                            ],
                        }
                    ]
                },
            },
        )
        self.assertEqual(bg_task["status"], "FINISH")
        self.assertEqual(len(bg_task["outputs"]), 2)
        self.assertEqual(bg_task["outputs"][0]["type"], "STRING")
        self.assertEqual(bg_task["outputs"][1]["value"], "https://example.test/media/subject.png")

    def test_check_balance_and_community_image_edit_quote(self) -> None:
        """check_balance 须正确解析余额并透传报错；community_image_edit 须走询价确认建单。"""
        bal = check_balance.check_balance(
            post_fn=lambda path, body: {
                "code": 0,
                "data": {
                    "site": "tensor",
                    "totalAvailableCredits": 268.3,
                    "dailyCredits": 48.1,
                    "dailyResetAt": 1799000000,
                    "purchasedCredits": 120.2,
                    "activityCredits": 100.0,
                },
            }
        )
        self.assertEqual(bal["site"], "tensor")
        self.assertEqual(bal["totalAvailableCredits"], 268.3)
        self.assertEqual(bal["activityCredits"], 100.0)

        with self.assertRaises(RuntimeError) as err_ctx:
            check_balance.check_balance(post_fn=lambda path, body: {"code": "16", "message": "auth error"})
        self.assertIn("auth error", str(err_ctx.exception))

        with self.assertRaises(SystemExit) as arg_exit:
            check_balance.main(["unexpected-arg"])
        self.assertNotEqual(arg_exit.exception.code, 0)

        edit_inputs = [
            {"type": "STRING", "value": "Restyle <image1>"},
            {"type": "STRING", "value": "1050163044371438618"},
            {"type": "ARRAY", "value": [{"url": "https://workspace.tusiassets.com/workspace/a.png", "mimeType": "image/png"}]},
            {"type": "OBJECT", "value": {"resolution": "1MP"}},
        ]
        quote = quote_task.quote_task(
            "community_image_edit",
            edit_inputs,
            post_fn=lambda path, body: {
                "code": 0,
                "data": {
                    "credits": 1.16,
                    "confirmation": "comm-edit-conf",
                    "imageDetail": {
                        "taskType": "IMAGE_EDIT",
                        "baseModelFamily": "Qwen-Image-2.1",
                        "steps": 8,
                        "defaultsSource": "model_suggest",
                    },
                },
            },
        )
        self.assertEqual(quote["confirmation"], "comm-edit-conf")
        self.assertEqual(quote["imageDetail"]["taskType"], "IMAGE_EDIT")
        with patch.object(create_task, "api_post") as mock_create, patch("builtins.print"):
            mock_create.return_value = {"code": 0, "data": {"task": {"id": "888", "status": "WAITING"}}}
            create_task.main(["community_image_edit", json.dumps(edit_inputs), "--confirmed-quote", quote["confirmation"]])
            mock_create.assert_called_once_with(
                "task",
                {"toolName": "community_image_edit", "inputs": edit_inputs, "confirmedQuote": "comm-edit-conf"},
            )


if __name__ == "__main__":
    unittest.main()
