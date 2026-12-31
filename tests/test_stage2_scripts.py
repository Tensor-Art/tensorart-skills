"""社区模型发现（model/search、model/detail）与高阶图像报价摘要脚本单元测试。"""

from __future__ import annotations

import os
import sys
import unittest

SCRIPTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "skills", "tensorart-generate", "scripts")
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import get_model_detail  # noqa: E402
import quote_task  # noqa: E402
import search_models  # noqa: E402


class TestStage2ModelDiscoveryScripts(unittest.TestCase):
    def test_search_models_payload_and_validation(self) -> None:
        captured = {}

        def fake_post(path, payload):
            captured["path"] = path
            captured["payload"] = payload
            return {
                "code": "0",
                "data": {
                    "models": [
                        {
                            "modelId": "880925362073133739",
                            "name": "KnightShiftMix",
                            "baseModel": "Illustrious",
                            "recommendedTools": ["community_text2image", "community_img2img", "community_inpaint"],
                        }
                    ],
                    "nextCursor": "10",
                    "hasMore": True,
                    "totalCount": "120",
                },
            }

        res = search_models.search_models(
            query="illustrious",
            model_types=["checkpoint", "LORA", "checkpoint"],
            base_models=["Illustrious"],
            sort="most_run",
            limit=10,
            cursor="5",
            post_fn=fake_post,
        )
        self.assertEqual(captured["path"], "model/search")
        self.assertEqual(captured["payload"]["modelTypes"], ["CHECKPOINT", "LORA"])
        self.assertEqual(captured["payload"]["sort"], "MOST_RUN")
        self.assertEqual(captured["payload"]["cursor"], "5")
        self.assertEqual(len(res["models"]), 1)
        self.assertTrue(res["hasMore"])

        with self.assertRaises(ValueError):
            search_models.search_models(limit=31, post_fn=fake_post)
        with self.assertRaises(ValueError):
            search_models.search_models(query="a" * 65, post_fn=fake_post)
        with self.assertRaises(ValueError):
            search_models.search_models(model_types=["INVALID"], post_fn=fake_post)
        with self.assertRaises(ValueError):
            search_models.search_models(sort="BAD_SORT", post_fn=fake_post)

    def test_get_model_detail_by_model_and_project_id(self) -> None:
        captured = {}

        def fake_post(path, payload):
            captured["path"] = path
            captured["payload"] = payload
            return {
                "code": "0",
                "data": {
                    "model": {
                        "modelId": "880925362073133739",
                        "projectId": "880925362073133700",
                        "name": "KnightShiftMix",
                        "requiresExplicitFileId": False,
                        "files": [{"modelFileId": "880925362073133740", "name": "ksm.safetensors"}],
                    }
                },
            }

        res = get_model_detail.get_model_detail(model_id="880925362073133739", post_fn=fake_post)
        self.assertEqual(captured["path"], "model/detail")
        self.assertEqual(captured["payload"], {"modelId": "880925362073133739"})
        self.assertEqual(res["model"]["modelId"], "880925362073133739")

        with self.assertRaises(ValueError):
            get_model_detail.get_model_detail(post_fn=fake_post)
        with self.assertRaises(ValueError):
            get_model_detail.get_model_detail(model_id="abc", post_fn=fake_post)

    def test_quote_summary_includes_stage2_image_controls(self) -> None:
        summary = quote_task.format_quote_summary({
            "credits": 4.2,
            "imageDetail": {
                "baseModelFamily": "Illustrious",
                "width": 896,
                "height": 1152,
                "steps": 20,
                "sampler": "euler",
                "scheduler": "normal",
                "defaultsSource": "explicit",
                "clipSkip": 2,
                "sdVae": "sdxl_vae.safetensors",
                "embeddings": [{"modelId": "1101"}],
                "hiresFix": {"upscaler": "4x-UltraSharp", "width": 1344, "height": 1728},
                "adetailers": [{"model": "face_yolov8n.pt"}],
                "controlnets": [{"model": "noobai_canny.safetensors", "module": "canny"}],
                "hasMask": True,
                "maskBlur": 8,
            },
        })
        for token in (
            "credits=4.2",
            "clipSkip=2",
            "sdVae=sdxl_vae.safetensors",
            "embeddings=1",
            "hires=4x-UltraSharp(1344x1728)",
            "adetailer=1",
            "controlnet=1",
            "inpaint(maskBlur=8)",
        ):
            self.assertIn(token, summary)


if __name__ == "__main__":
    unittest.main()
