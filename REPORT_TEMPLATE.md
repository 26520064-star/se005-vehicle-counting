# SE005 Final Project Report — Vehicle Counting

## 1. Problem & Intended User
- **Problem:** Counting vehicles (cars and motorcycles) manually in street or intersection photos takes time.
- **Intended User:** Traffic observers, municipal staff, or students analyzing street density from single photos.

## 2. Main Requirement, Input, and Output
- **Main Requirement:** A single-screen web app where a user uploads one traffic photo, clicks **Count Vehicles**, and gets the estimated count of cars and motorcycles.
- **Input:** 1 traffic photo (`JPG`, `PNG`, or `WebP`, up to 5 MB).
- **Output:** Integer counts for `Cars`, `Motorcycles`, `Total Vehicles`, and a 1-sentence note.

## 3. Design & AI Model Explanation
- **Frontend:** `static/index.html` (file picker, image preview, "Count Vehicles" button, result cards).
- **Backend:** `app.py` (Python HTTP server handling `GET /`, `GET /health`, `GET /api/prompt`, `POST /api/count`).
- **AI Model:** Anthropic Claude Haiku 5.5 (`claude-haiku-5-5`) called via Messages REST API.
- **Prompt Used:**
  > Inspect the provided traffic photo and count ONLY clearly visible vehicles in two categories: `cars` and `motorcycles`. Exclude bicycles, pedestrians, and blurry distant objects. Return strict JSON `{"cars": <int>, "motorcycles": <int>, "notes": "<1 sentence>"}`.

## 4. Test Cases (Sample Photos Ready in `sample_images/`)
Run `python run_test_cases.py` with your `ANTHROPIC_API_KEY` (or upload each photo in the web UI at `http://localhost:8000`) and record the actual results below:

| Case | Input Photo (`sample_images/`) | Expected Result | Actual Result | Pass/Notes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `sample_images/case1_daytime_traffic.jpg` — Clear daytime street with 3 cars & 4 motorcycles | Cars: 3, Motorcycles: 4 (Total: 7) | *(Run with `ANTHROPIC_API_KEY` & record)* | |
| 2 | `sample_images/case2_empty_road.jpg` — Empty daytime road with no vehicles | Cars: 0, Motorcycles: 0 (Total: 0) | *(Run with `ANTHROPIC_API_KEY` & record)* | |
| 3 | `sample_images/case3_crowded_night.jpg` — Crowded nighttime intersection with glare, buses & occlusion | High count (~20+ cars, ~25+ motorcycles; undercount expected) | *(Run with `ANTHROPIC_API_KEY` & record)* | |

## 5. Independent Learning & AI Tool Reflection (Required on Slide 8)
- **One thing learned independently:** *(Example: How Docker `Dockerfile` packages a Python web server and exposes port 8000, or how Vision-Language Models enforce JSON output via `responseMimeType`.)*
- **One AI suggestion tested or changed:** *(Example: AI initially suggested parsing `multipart/form-data` with Python's `cgi` module, which was removed in Python 3.13+; we tested it, noticed the issue, and switched to sending base64 JSON from the browser.)*

## 6. Team Member Contributions
| Member Name | Student ID | Contribution |
| :--- | :--- | :--- |
| Member 1 | ... | Backend API, VLM prompt design, unit tests |
| Member 2 | ... | Single-screen Web UI, CSS styling, API integration |
| Member 3 | ... | Dockerfile, README, 3 test cases & presentation slides |
