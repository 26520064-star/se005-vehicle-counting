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

## 4. Test Cases (Actual Results Recorded with Claude Haiku 5.5)
Executed via `python run_test_cases.py` against `claude-haiku-5-5` (Anthropic Messages API):

| Case | Input Photo (`sample_images/`) | Expected Result | Actual Result | Pass/Notes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `sample_images/case1_daytime_traffic.jpg` — Clear daytime street with 3 cars & 4 motorcycles | Cars: 3, Motorcycles: 4 (Total: 7) | **Cars: 3, Motorcycles: 4 (Total: 7)** | **Pass** — Exact match. Three cars (silver sedan, white hatchback, dark blue SUV) and four motorcycles detected (`1,563 in / 243 out tokens`). |
| 2 | `sample_images/case2_empty_road.jpg` — Empty daytime road with no vehicles | Cars: 0, Motorcycles: 0 (Total: 0) | **Cars: 0, Motorcycles: 0 (Total: 0)** | **Pass** — Exact match. Wide empty urban avenue correctly identified as 0 vehicles (`1,563 in / 71 out tokens`). |
| 3 | `sample_images/case3_crowded_night.jpg` — Crowded nighttime intersection with glare, buses & occlusion | Many cars (~20+) & motorcycles (~25+); approximate count expected | **Cars: 42, Motorcycles: 60 (Total: 102)** | **Pass (Approximate)** — Dense nighttime intersection; model correctly noted counts are approximate due to distant occlusion/blur (`1,563 in / 798 out tokens`). |

## 5. Independent Learning & AI Tool Reflection (Required on Slide 8)
- **One thing learned independently:** How Vision-Language Models tokenize images (~1,563 input tokens per ~1 MB street photo) and how Docker (`Dockerfile` + `.dockerignore`) packages a Python web server cleanly on port `8000` without bundling secrets (`.env`).
- **One AI suggestion tested or changed:** Two real adjustments verified by testing: (1) Avoided Python's removed `cgi` module (deprecated/removed in Python 3.13+) by uploading images as base64 JSON from browser `FileReader`; (2) Initial `max_tokens=256` worked on simple scenes (Cases 1–2) but failed on the crowded night intersection (Case 3) because Claude Haiku 5.5 needed ~798 output/thinking tokens — testing caught the error and we increased `max_tokens` to `2048`.

## 6. Team Member Contributions
| Member Name | Student ID | Contribution |
| :--- | :--- | :--- |
| Member 1 | ... | Backend API, VLM prompt design, unit tests |
| Member 2 | ... | Single-screen Web UI, CSS styling, API integration |
| Member 3 | ... | Dockerfile, README, 3 test cases & presentation slides |
