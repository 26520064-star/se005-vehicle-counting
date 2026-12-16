"""Vehicle Counting Web App (SE005 Final Project).

A minimal single-screen web application that accepts a traffic photo,
sends it to Anthropic Claude Vision (claude-haiku-5-5) with a structured prompt,
and returns the counted number of cars and motorcycles.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

STATIC_DIR = Path(__file__).resolve().parent / "static"
ENV_FILE = Path(__file__).resolve().parent / ".env"
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB limit (Anthropic image API limit)
DEFAULT_MODEL = "claude-haiku-5-5"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

# Prompt shown and explained in the SE005 report & presentation (Slide 3).
VEHICLE_COUNT_PROMPT = """You are a precise traffic image analyzer.
Scan the ENTIRE traffic photo systematically from top-to-bottom and left-to-right across ALL lanes (foreground, middle, background, and partially visible vehicles near the frame edges).

Identify every visible motor vehicle in two categories:
1. "car_items": list every four-wheeled motor vehicle (sedan, hatchback, SUV, van, taxi, pickup truck, box truck, commercial truck, bus) as a short 2-4 word label like "top-left dark car" or "left white box truck".
2. "motorcycle_items": list every motorcycle, motorbike, or scooter as a short 2-4 word label.

Do NOT count bicycles, pedestrians, or street furniture. Do NOT double-count the same vehicle.
If a photo shows overlaid bounding boxes, still inspect the entire image including vehicles with or without boxes.

Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{
  "car_items": ["<short label>", ...],
  "motorcycle_items": ["<short label>", ...],
  "cars": <exact length of car_items>,
  "motorcycles": <exact length of motorcycle_items>,
  "notes": "<short 1-sentence observation>"
}
"""


@dataclass(frozen=True)
class CountResult:
    """Structured vehicle counting response returned to the frontend."""

    cars: int
    motorcycles: int
    total: int
    notes: str
    model: str
    demo_mode: bool = False
    input_tokens: int | None = None
    output_tokens: int | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "cars": self.cars,
            "motorcycles": self.motorcycles,
            "total": self.total,
            "notes": self.notes,
            "model": self.model,
            "demo_mode": self.demo_mode,
        }
        if self.input_tokens is not None:
            data["input_tokens"] = self.input_tokens
        if self.output_tokens is not None:
            data["output_tokens"] = self.output_tokens
        return data


class AppError(Exception):
    """Domain error mapped to an HTTP status code and user-friendly message."""

    def __init__(self, message: str, status_code: int = HTTPStatus.BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _read_dotenv_value(var_name: str, env_file: Path | None = None) -> str:
    """Read a single key from a local .env file if present."""
    target = env_file if env_file is not None else ENV_FILE
    if not target.is_file():
        return ""
    for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() == var_name:
            return value.strip().strip('"').strip("'")
    return ""


def get_anthropic_api_key(env_file: Path | None = None) -> str:
    """Read ANTHROPIC_API_KEY from environment variables or local .env file."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if key:
        return key
    cleaned = _read_dotenv_value("ANTHROPIC_API_KEY", env_file=env_file)
    if cleaned and cleaned != "PASTE_YOUR_ANTHROPIC_API_KEY_HERE":
        return cleaned
    return ""


def get_anthropic_model(env_file: Path | None = None) -> str:
    """Read ANTHROPIC_MODEL from environment variables, .env, or default."""
    model = os.environ.get("ANTHROPIC_MODEL", "").strip()
    if model:
        return model
    dotenv_model = _read_dotenv_value("ANTHROPIC_MODEL", env_file=env_file)
    return dotenv_model or DEFAULT_MODEL


def detect_image_mime_type(raw_bytes: bytes, fallback: str = "") -> str:
    """Detect real image MIME type from binary magic bytes (prevents misnamed file extensions)."""
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(raw_bytes) >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return "image/webp"
    return fallback


def validate_image_payload(image_base64: str, mime_type: str) -> bytes:
    """Validate uploaded image mime type, base64 encoding, and byte size."""
    if not image_base64 or not isinstance(image_base64, str):
        raise AppError("Missing image data. Please upload a traffic photo.")

    # Strip data URL prefix if caller included one (e.g. "data:image/jpeg;base64,...")
    if "," in image_base64 and image_base64.lstrip().startswith("data:"):
        image_base64 = image_base64.split(",", 1)[1]

    try:
        raw_bytes = base64.b64decode(image_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AppError("Invalid base64 image data.") from exc

    if not raw_bytes:
        raise AppError("Uploaded image is empty.")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise AppError("Image is too large (max 5 MB).")

    detected_mime = detect_image_mime_type(raw_bytes, fallback=mime_type)
    if detected_mime not in ALLOWED_MIME_TYPES:
        allowed = ", ".join(sorted(ALLOWED_MIME_TYPES))
        raise AppError(f"Unsupported image type '{detected_mime}'. Allowed: {allowed}.")

    return raw_bytes


def parse_vlm_json(
    raw_text: str,
    model_name: str,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> CountResult:
    """Extract and validate vehicle counts from the VLM text output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise AppError(
                "Model returned an unreadable response. Please try another photo.",
                HTTPStatus.BAD_GATEWAY,
            )
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise AppError(
                "Model response was not valid JSON.",
                HTTPStatus.BAD_GATEWAY,
            ) from exc

    if not isinstance(data, dict):
        raise AppError("Model response JSON must be an object.", HTTPStatus.BAD_GATEWAY)

    car_items = data.get("car_items")
    motorcycle_items = data.get("motorcycle_items")

    if isinstance(car_items, list):
        cars = len([item for item in car_items if str(item).strip()])
    else:
        cars = _parse_non_negative_int(data.get("cars"), "cars")

    if isinstance(motorcycle_items, list):
        motorcycles = len([item for item in motorcycle_items if str(item).strip()])
    else:
        motorcycles = _parse_non_negative_int(data.get("motorcycles"), "motorcycles")

    notes = str(data.get("notes", "")).strip() or "Count completed."

    return CountResult(
        cars=cars,
        motorcycles=motorcycles,
        total=cars + motorcycles,
        notes=notes,
        model=model_name,
        demo_mode=False,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


def _parse_non_negative_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AppError(
            f"Model returned an invalid '{field_name}' count.",
            HTTPStatus.BAD_GATEWAY,
        )
    return value


def call_anthropic_vlm(
    image_bytes: bytes,
    mime_type: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
) -> CountResult:
    """Call Anthropic Messages API with the traffic image and prompt."""
    actual_mime = detect_image_mime_type(image_bytes, fallback=mime_type)
    payload = {
        "model": model,
        "max_tokens": 4096,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": actual_mime,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        },
                    },
                    {
                        "type": "text",
                        "text": VEHICLE_COUNT_PROMPT,
                    },
                ],
            }
        ],
    }

    req = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise AppError(
            f"Anthropic API error (HTTP {exc.code}): {detail[:250]}",
            HTTPStatus.BAD_GATEWAY,
        ) from exc
    except urllib.error.URLError as exc:
        raise AppError(
            f"Could not reach Anthropic API: {exc.reason}",
            HTTPStatus.BAD_GATEWAY,
        ) from exc

    content_blocks = body.get("content")
    if not isinstance(content_blocks, list):
        raise AppError(
            "Unexpected Anthropic API response structure.",
            HTTPStatus.BAD_GATEWAY,
        )

    text_parts = [
        block.get("text", "")
        for block in content_blocks
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    text = "\n".join(part for part in text_parts if part).strip()
    if not text:
        raise AppError(
            "Anthropic API returned no text content.",
            HTTPStatus.BAD_GATEWAY,
        )

    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    return parse_vlm_json(
        text,
        model_name=body.get("model", model),
        input_tokens=usage.get("input_tokens"),
        output_tokens=usage.get("output_tokens"),
    )


def run_demo_counter(image_bytes: bytes, mime_type: str) -> CountResult:
    """Explicit offline demo mode used only when --demo / DEMO_MODE=1 is set."""
    cars = (len(image_bytes) % 5) + 1
    motorcycles = (len(image_bytes) % 7) + 2
    return CountResult(
        cars=cars,
        motorcycles=motorcycles,
        total=cars + motorcycles,
        notes=(
            f"Demo mode active ({mime_type}, {len(image_bytes)} bytes). "
            "Set ANTHROPIC_API_KEY for real AI counting."
        ),
        model="demo-offline-placeholder",
        demo_mode=True,
    )


CounterFn = Callable[[bytes, str], CountResult]


def build_default_counter(demo_mode: bool = False) -> CounterFn:
    """Build the vehicle counting callable from runtime environment config."""
    if demo_mode:
        return run_demo_counter

    def _count(image_bytes: bytes, mime_type: str) -> CountResult:
        api_key = get_anthropic_api_key()
        if not api_key:
            raise AppError(
                "ANTHROPIC_API_KEY is not set. Paste your key into .env or set ANTHROPIC_API_KEY, or start with --demo.",
                HTTPStatus.SERVICE_UNAVAILABLE,
            )
        return call_anthropic_vlm(
            image_bytes=image_bytes,
            mime_type=mime_type,
            api_key=api_key,
            model=get_anthropic_model(),
        )

    return _count


def handle_get_request(path: str) -> tuple[int, str, bytes]:
    """Handle GET routes and return (status_code, content_type, body_bytes)."""
    if path == "/" or path == "/index.html":
        file_path = STATIC_DIR / "index.html"
        if not file_path.is_file():
            return (
                HTTPStatus.NOT_FOUND,
                "application/json; charset=utf-8",
                json.dumps({"error": "Missing index.html"}).encode("utf-8"),
            )
        return (HTTPStatus.OK, "text/html; charset=utf-8", file_path.read_bytes())

    if path == "/health":
        body = {
            "status": "ok",
            "model": get_anthropic_model(),
            "api_key_configured": bool(get_anthropic_api_key()),
        }
        return (HTTPStatus.OK, "application/json; charset=utf-8", json.dumps(body).encode("utf-8"))

    if path == "/api/prompt":
        body = {"prompt": VEHICLE_COUNT_PROMPT}
        return (HTTPStatus.OK, "application/json; charset=utf-8", json.dumps(body).encode("utf-8"))

    return (
        HTTPStatus.NOT_FOUND,
        "application/json; charset=utf-8",
        json.dumps({"error": "Not found"}).encode("utf-8"),
    )


def handle_post_request(path: str, raw_body: bytes, counter_fn: CounterFn) -> tuple[int, bytes]:
    """Handle POST routes and return (status_code, json_body_bytes)."""
    if path != "/api/count":
        return (HTTPStatus.NOT_FOUND, json.dumps({"error": "Not found"}).encode("utf-8"))

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return (
            HTTPStatus.BAD_REQUEST,
            json.dumps({"error": "Request body must be valid JSON."}).encode("utf-8"),
        )

    if not isinstance(payload, dict):
        return (
            HTTPStatus.BAD_REQUEST,
            json.dumps({"error": "JSON body must be an object."}).encode("utf-8"),
        )

    try:
        image_bytes = validate_image_payload(
            payload.get("image_base64", ""),
            payload.get("mime_type", ""),
        )
        actual_mime = detect_image_mime_type(image_bytes, fallback=payload.get("mime_type", ""))
        result = counter_fn(image_bytes, actual_mime)
    except AppError as exc:
        return (exc.status_code, json.dumps({"error": exc.message}).encode("utf-8"))

    return (HTTPStatus.OK, json.dumps(result.to_dict()).encode("utf-8"))


def make_handler(counter_fn: CounterFn) -> type[BaseHTTPRequestHandler]:
    """Create an HTTP request handler bound to a specific counter function."""

    class VehicleCountingHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, content_type, data = handle_get_request(self.path)
            self._write_response(status, content_type, data)

        def do_POST(self) -> None:
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."})
                return

            if content_length <= 0 or content_length > MAX_IMAGE_BYTES * 2:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Request body is empty or exceeds size limit."},
                )
                return

            raw_body = self.rfile.read(content_length)
            status, data = handle_post_request(self.path, raw_body, counter_fn)
            self._write_response(status, "application/json; charset=utf-8", data)

        def log_message(self, format: str, *args: Any) -> None:
            if sys.stderr is not None:
                sys.stderr.write(f"[http] {self.address_string()} - {format % args}\n")

        def _send_json(self, status: int, body: dict[str, Any]) -> None:
            self._write_response(
                status,
                "application/json; charset=utf-8",
                json.dumps(body).encode("utf-8"),
            )

        def _write_response(self, status: int, content_type: str, data: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return VehicleCountingHandler


def create_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    demo_mode: bool = False,
    counter_fn: CounterFn | None = None,
) -> ThreadingHTTPServer:
    """Create and return an HTTP server instance without starting the loop."""
    fn = counter_fn if counter_fn is not None else build_default_counter(demo_mode=demo_mode)
    return ThreadingHTTPServer((host, port), make_handler(fn))


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    demo_mode = "--demo" in sys.argv or os.environ.get("DEMO_MODE") == "1"

    server = create_server(host=host, port=port, demo_mode=demo_mode)
    mode_label = (
        "DEMO MODE (placeholder)"
        if demo_mode
        else f"ANTHROPIC VLM ({get_anthropic_model()})"
    )
    if sys.stdout is not None:
        print(f"Vehicle Counting Web App running at http://localhost:{port} [{mode_label}]")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if sys.stdout is not None:
            print("\nShutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
