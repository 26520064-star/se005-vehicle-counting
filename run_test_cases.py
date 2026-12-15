"""Batch runner for the 3 SE005 sample traffic test cases.

Usage:
    # With real Anthropic API key:
    $env:ANTHROPIC_API_KEY="YOUR_KEY"
    python run_test_cases.py

    # Offline pipeline check (placeholder counts):
    python run_test_cases.py --demo
"""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import app

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_images"

TEST_CASES = [
    (
        1,
        "case1_daytime_traffic.jpg",
        "Clear daytime street with 3 cars & 4 motorcycles",
        "Cars: 3, Motorcycles: 4 (Total: 7)",
    ),
    (
        2,
        "case2_empty_road.jpg",
        "Empty daytime road (no vehicles)",
        "Cars: 0, Motorcycles: 0 (Total: 0)",
    ),
    (
        3,
        "case3_crowded_night.jpg",
        "Crowded nighttime intersection with glare & occlusion",
        "Many cars (~20+) & motorcycles (~25+); some undercount expected",
    ),
]


def main() -> None:
    demo_mode = "--demo" in sys.argv
    counter = app.build_default_counter(demo_mode=demo_mode)

    print("| Case | Image | Expected Result | Actual Result | Notes |")
    print("| :--- | :--- | :--- | :--- | :--- |")
    for case_num, filename, description, expected in TEST_CASES:
        path = SAMPLE_DIR / filename
        if not path.is_file():
            print(f"| {case_num} | `{filename}` | {expected} | MISSING FILE | {description} |")
            continue

        raw_bytes = path.read_bytes()
        b64_data = base64.b64encode(raw_bytes).decode("ascii")
        validated = app.validate_image_payload(b64_data, "image/jpeg")
        result = counter(validated, "image/jpeg")

        actual = f"Cars: {result.cars}, Motorcycles: {result.motorcycles} (Total: {result.total})"
        if result.demo_mode:
            actual = f"[DEMO] {actual}"
        token_note = ""
        if result.input_tokens is not None and result.output_tokens is not None:
            token_note = f" [{result.input_tokens} in / {result.output_tokens} out tokens]"
        notes = result.notes.replace("|", "/") + token_note
        print(f"| {case_num} | `sample_images/{filename}` | {expected} | {actual} | {notes} |")


if __name__ == "__main__":
    main()
