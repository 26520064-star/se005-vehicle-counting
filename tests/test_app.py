"""Unit and route-dispatch tests for the Vehicle Counting web app."""

from __future__ import annotations

import base64
import json
import os
import tempfile
import unittest
from pathlib import Path

import app

# Minimal 1x1 valid PNG bytes for upload validation tests.
SAMPLE_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)
SAMPLE_PNG_B64 = base64.b64encode(SAMPLE_PNG_BYTES).decode("ascii")


class ValidationAndParsingTests(unittest.TestCase):
    def test_validate_image_payload_accepts_valid_png(self) -> None:
        raw = app.validate_image_payload(SAMPLE_PNG_B64, "image/png")
        self.assertEqual(raw, SAMPLE_PNG_BYTES)

    def test_validate_image_payload_strips_data_url_prefix(self) -> None:
        data_url = f"data:image/png;base64,{SAMPLE_PNG_B64}"
        raw = app.validate_image_payload(data_url, "image/png")
        self.assertEqual(raw, SAMPLE_PNG_BYTES)

    def test_validate_image_payload_rejects_unsupported_mime(self) -> None:
        gif_b64 = base64.b64encode(b"GIF89a\x01\x00\x01\x00").decode("ascii")
        with self.assertRaises(app.AppError) as ctx:
            app.validate_image_payload(gif_b64, "image/gif")
        self.assertEqual(ctx.exception.status_code, 400)

    def test_detect_image_mime_overrides_mismatched_extension(self) -> None:
        fake_jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF"
        fake_jpeg_b64 = base64.b64encode(fake_jpeg).decode("ascii")
        seen_mime: list[str] = []

        def capture_counter(image_bytes: bytes, mime_type: str) -> app.CountResult:
            seen_mime.append(mime_type)
            return app.CountResult(cars=1, motorcycles=0, total=1, notes="ok", model="m")

        payload = json.dumps({"image_base64": fake_jpeg_b64, "mime_type": "image/webp"}).encode(
            "utf-8"
        )
        status, _ = app.handle_post_request("/api/count", payload, capture_counter)
        self.assertEqual(status, 200)
        self.assertEqual(seen_mime, ["image/jpeg"])

    def test_validate_image_payload_rejects_invalid_base64(self) -> None:
        with self.assertRaises(app.AppError):
            app.validate_image_payload("not-valid-base64!!!", "image/jpeg")

    def test_parse_vlm_json_clean_and_fenced(self) -> None:
        fenced = '```json\n{"cars": 4, "motorcycles": 7, "notes": "Busy intersection."}\n```'
        result = app.parse_vlm_json(
            fenced,
            model_name="claude-haiku-5-5",
            input_tokens=1100,
            output_tokens=32,
        )
        self.assertEqual(result.cars, 4)
        self.assertEqual(result.motorcycles, 7)
        self.assertEqual(result.total, 11)
        self.assertEqual(result.notes, "Busy intersection.")
        self.assertEqual(result.input_tokens, 1100)
        self.assertEqual(result.output_tokens, 32)

    def test_parse_vlm_json_rejects_negative_or_bool(self) -> None:
        with self.assertRaises(app.AppError):
            app.parse_vlm_json('{"cars": -1, "motorcycles": 2}', model_name="m")
        with self.assertRaises(app.AppError):
            app.parse_vlm_json('{"cars": true, "motorcycles": 2}', model_name="m")

    def test_parse_vlm_json_uses_enumerated_item_lists(self) -> None:
        raw = json.dumps(
            {
                "car_items": ["top-left sedan", "center SUV", "right pickup"],
                "motorcycle_items": ["left scooter"],
                "cars": 2,
                "motorcycles": 1,
                "notes": "Enumerated 3 cars and 1 motorcycle.",
            }
        )
        result = app.parse_vlm_json(raw, model_name="claude-haiku-5-5")
        self.assertEqual(result.cars, 3)
        self.assertEqual(result.motorcycles, 1)
        self.assertEqual(result.total, 4)

    def test_missing_api_key_raises_503(self) -> None:
        old_key = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_env_file = app.ENV_FILE
        try:
            app.ENV_FILE = Path("__nonexistent_env_file__")
            counter = app.build_default_counter(demo_mode=False)
            with self.assertRaises(app.AppError) as ctx:
                counter(SAMPLE_PNG_BYTES, "image/png")
            self.assertEqual(ctx.exception.status_code, 503)
        finally:
            app.ENV_FILE = old_env_file
            if old_key is not None:
                os.environ["ANTHROPIC_API_KEY"] = old_key

    def test_get_anthropic_config_reads_dotenv(self) -> None:
        old_key = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_model = os.environ.pop("ANTHROPIC_MODEL", None)
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                env_path = Path(tmpdir) / ".env"
                env_path.write_text(
                    '# comment\nANTHROPIC_API_KEY="sk-ant-test-123"\nANTHROPIC_MODEL=claude-haiku-5-5\n',
                    encoding="utf-8",
                )
                self.assertEqual(app.get_anthropic_api_key(env_path), "sk-ant-test-123")
                self.assertEqual(app.get_anthropic_model(env_path), "claude-haiku-5-5")

                env_path.write_text(
                    "ANTHROPIC_API_KEY=PASTE_YOUR_ANTHROPIC_API_KEY_HERE\n", encoding="utf-8"
                )
                self.assertEqual(app.get_anthropic_api_key(env_path), "")
        finally:
            if old_key is not None:
                os.environ["ANTHROPIC_API_KEY"] = old_key
            if old_model is not None:
                os.environ["ANTHROPIC_MODEL"] = old_model


class RouteDispatchTests(unittest.TestCase):
    def test_get_routes(self) -> None:
        status, ctype, html_bytes = app.handle_get_request("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("Vehicle Counting", html_bytes.decode("utf-8"))

        status, _, health_bytes = app.handle_get_request("/health")
        self.assertEqual(status, 200)
        health = json.loads(health_bytes)
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["model"], "claude-haiku-5-5")

        status, _, prompt_bytes = app.handle_get_request("/api/prompt")
        self.assertEqual(status, 200)
        self.assertIn("motorcycles", json.loads(prompt_bytes)["prompt"])

        status, _, _ = app.handle_get_request("/unknown")
        self.assertEqual(status, 404)

    def test_post_count_with_mock_and_demo_mode(self) -> None:
        def fake_counter(image_bytes: bytes, mime_type: str) -> app.CountResult:
            self.assertEqual(image_bytes, SAMPLE_PNG_BYTES)
            self.assertEqual(mime_type, "image/png")
            return app.CountResult(
                cars=3,
                motorcycles=5,
                total=8,
                notes="3 cars and 5 motorcycles detected.",
                model="claude-haiku-5-5",
                demo_mode=False,
                input_tokens=1050,
                output_tokens=28,
            )

        payload = json.dumps({"image_base64": SAMPLE_PNG_B64, "mime_type": "image/png"}).encode(
            "utf-8"
        )
        status, resp_bytes = app.handle_post_request("/api/count", payload, fake_counter)
        self.assertEqual(status, 200)
        body = json.loads(resp_bytes)
        self.assertEqual(body["cars"], 3)
        self.assertEqual(body["motorcycles"], 5)
        self.assertEqual(body["total"], 8)
        self.assertEqual(body["input_tokens"], 1050)
        self.assertEqual(body["output_tokens"], 28)

        demo_counter = app.build_default_counter(demo_mode=True)
        status, demo_bytes = app.handle_post_request("/api/count", payload, demo_counter)
        self.assertEqual(status, 200)
        demo_body = json.loads(demo_bytes)
        self.assertTrue(demo_body["demo_mode"])
        self.assertEqual(demo_body["total"], demo_body["cars"] + demo_body["motorcycles"])

    def test_post_count_rejects_bad_inputs(self) -> None:
        demo_counter = app.build_default_counter(demo_mode=True)

        status, _ = app.handle_post_request("/api/count", b"{not-json", demo_counter)
        self.assertEqual(status, 400)

        bad_payload = json.dumps({"image_base64": "bad!", "mime_type": "image/png"}).encode("utf-8")
        status, _ = app.handle_post_request("/api/count", bad_payload, demo_counter)
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
