"""REQ-279 阶段一新增/增强脚本离线单元测试（cancel_task / list_tasks / query_task 审核轮询）。"""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "tensorart-generate" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import cancel_task  # noqa: E402
import list_tasks  # noqa: E402
import query_task  # noqa: E402


class TestCancelTaskScript(unittest.TestCase):
    def test_cancel_task_success_and_idempotent(self) -> None:
        captured = {}

        def fake_post(path: str, data: dict) -> dict:
            captured["path"] = path
            captured["data"] = data
            return {
                "code": 0,
                "data": {
                    "taskId": "1083797940436222195",
                    "status": "CANCELED",
                    "alreadyCanceled": False,
                    "creditsRefunded": True,
                },
            }

        res = cancel_task.cancel_task("1083797940436222195", post_fn=fake_post)
        self.assertEqual(captured["path"], "task/cancel")
        self.assertEqual(captured["data"], {"taskId": "1083797940436222195"})
        self.assertTrue(res["creditsRefunded"])
        self.assertFalse(res["alreadyCanceled"])

    def test_cancel_task_rejects_invalid_id_and_api_error(self) -> None:
        for bad in ("", "0", "-5", "abc"):
            with self.assertRaises(ValueError):
                cancel_task.cancel_task(bad, post_fn=lambda *_: {})
        with self.assertRaises(RuntimeError):
            cancel_task.cancel_task("100", post_fn=lambda *_: {"code": 3, "message": "task is running"})


class TestListTasksScript(unittest.TestCase):
    def test_list_tasks_filters_and_pagination(self) -> None:
        captured = {}

        def fake_post(path: str, data: dict) -> dict:
            captured["path"] = path
            captured["data"] = data
            return {
                "code": 0,
                "data": {
                    "tasks": [{"id": "200", "status": "FINISH", "credits": 1.2}],
                    "nextCursor": "200",
                    "hasMore": True,
                },
            }

        res = list_tasks.list_tasks(
            limit=10,
            cursor="300",
            status="finish",
            tool_name="community_text2image",
            post_fn=fake_post,
        )
        self.assertEqual(captured["path"], "task/list")
        self.assertEqual(
            captured["data"],
            {
                "limit": 10,
                "cursor": "300",
                "status": "FINISH",
                "toolName": "community_text2image",
            },
        )
        self.assertEqual(len(res["tasks"]), 1)
        self.assertEqual(res["nextCursor"], "200")
        self.assertTrue(res["hasMore"])

    def test_list_tasks_validation(self) -> None:
        with self.assertRaises(ValueError):
            list_tasks.list_tasks(limit=0, post_fn=lambda *_: {})
        with self.assertRaises(ValueError):
            list_tasks.list_tasks(limit=51, post_fn=lambda *_: {})
        with self.assertRaises(ValueError):
            list_tasks.list_tasks(status="INVALID", post_fn=lambda *_: {})
        with self.assertRaises(ValueError):
            list_tasks.list_tasks(cursor="not-a-number", post_fn=lambda *_: {})


class TestQueryTaskModerationPolling(unittest.TestCase):
    def test_poll_waits_for_reviewing_output_then_succeeds(self) -> None:
        responses = iter([
            {
                "id": "500",
                "status": "FINISH",
                "credits": 1.0,
                "outputs": [{"type": "STRING", "value": "", "moderationStatus": "REVIEWING"}],
            },
            {
                "id": "500",
                "status": "FINISH",
                "credits": 1.0,
                "outputs": [{
                    "type": "STRING",
                    "value": "https://signed.example/ok.png",
                    "seed": 12345,
                    "width": 1024,
                    "height": 1024,
                    "mimeType": "image/png",
                    "moderationStatus": "PASSED",
                }],
            },
        ])
        out = io.StringIO()
        err = io.StringIO()
        with patch.object(query_task, "query_once", side_effect=lambda _: next(responses)), \
             patch.object(query_task.time, "sleep", return_value=None), \
             redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                query_task.main(["500", "--poll", "--max-attempts", "5", "--interval", "0.01"])
        self.assertEqual(ctx.exception.code, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(parsed["outputs"][0]["moderationStatus"], "PASSED")
        self.assertEqual(parsed["outputs"][0]["seed"], 12345)
        self.assertIn("等待内容审核完成", err.getvalue())

    def test_poll_prints_fail_reason_on_exception(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        task = {
            "id": "501",
            "status": "EXCEPTION",
            "failCode": "SAFETY_BLOCKED",
            "failMessage": "Prompt blocked by safety policy",
        }
        with patch.object(query_task, "query_once", return_value=task), \
             redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                query_task.main(["501", "--poll", "--max-attempts", "2", "--interval", "0.01"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("SAFETY_BLOCKED", err.getvalue())
        self.assertIn("Prompt blocked by safety policy", err.getvalue())


if __name__ == "__main__":
    unittest.main()
