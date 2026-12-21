# SE005 Final Project Report — Vehicle Counting

## 1. Problem & Intended User
- **Problem:** Counting vehicles (cars and motorcycles) manually in street or intersection photos takes time and is prone to human error.
- **Intended User:** Traffic observers, municipal staff, or students analyzing street density from single photos.

## 2. Main Requirement, Input, and Output
- **Main Requirement:** A single-screen web app where a user uploads one traffic photo, clicks **Count Vehicles**, and gets the estimated count of cars and motorcycles.
- **Input:** 1 traffic photo (`JPG`, `PNG`, or `WebP`, up to 5 MB). Backend detects real binary magic bytes so misnamed file extensions (e.g., JPEG saved as `.webp`) are handled safely.
- **Output:** Integer counts for `Cars`, `Motorcycles`, `Total Vehicles`, real token usage (`input_tokens` / `output_tokens`), and a 1-sentence observation note.

## 3. Design & AI Model Explanation
- **Frontend:** `static/index.html` (file picker, image preview, "Count Vehicles" button, result cards, collapsible VLM prompt panel).
- **Backend:** `app.py` (zero-dependency Python HTTP server handling `GET /`, `GET /health`, `GET /api/prompt`, `POST /api/count`).
- **AI Model:** Anthropic Claude Haiku 5.5 (`claude-haiku-5-5`) called via Messages REST API (`max_tokens=4096`).
- **Prompt Used (*Enumerate-then-Count*):**
  > Scan the ENTIRE traffic photo systematically from top-to-bottom and left-to-right across ALL lanes (foreground, middle, background, and partially visible vehicles near edges). List every four-wheeled motor vehicle in `car_items` and every motorcycle/scooter in `motorcycle_items`. Exclude bicycles and pedestrians. Return strict JSON `{"car_items": [...], "motorcycle_items": [...], "cars": <int>, "motorcycles": <int>, "notes": "<1 sentence>"}`. Backend computes counts directly from the enumerated lists to avoid arithmetic mismatches.

## 4. Test Cases (Actual Results Recorded with Claude Haiku 5.5)
Executed via `python run_test_cases.py` against `claude-haiku-5-5` (Anthropic Messages API):

| Case | Input Photo (`sample_images/`) | Expected Result | Actual Result | Pass/Notes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `sample_images/case1_daytime_traffic.jpg` — Clear daytime street with 3 cars & 4 motorcycles | Cars: 3, Motorcycles: 4 (Total: 7) | **Cars: 3, Motorcycles: 4 (Total: 7)** | **Pass** — Exact match. Three cars (silver sedan, white hatchback, dark blue SUV) and four motorcycles detected (`1,741 in / 358 out tokens`). |
| 2 | `sample_images/case2_empty_road.jpg` — Empty daytime road with no vehicles | Cars: 0, Motorcycles: 0 (Total: 0) | **Cars: 0, Motorcycles: 0 (Total: 0)** | **Pass** — Exact match. Wide empty urban avenue correctly identified as 0 vehicles (`1,741 in / 164 out tokens`). |
| 3 | `sample_images/case3_crowded_night.jpg` — Crowded nighttime intersection with glare, buses & occlusion | Many cars (~20+) & motorcycles (~25+); approximate count expected | **Cars: 42, Motorcycles: 60 (Total: 102)** | **Pass (Approximate)** — Dense nighttime intersection; model correctly noted counts are approximate due to distant occlusion/blur (`1,563 in / 798 out tokens`). |

## 5. Independent Learning & AI Tool Reflection (Required on Slide 8)
- **One thing learned independently:** How Vision-Language Models tokenize images (~1,563–1,741 input tokens per ~1 MB street photo), how *Enumerate-then-Count* prompting improves visual counting accuracy, and how Docker (`Dockerfile` + `.dockerignore`) packages a Python web server cleanly on port `8000` without bundling secrets (`.env`).
- **AI suggestions tested or changed (real bugs caught by running the code):**
  1. Avoided Python's removed `cgi` module (removed in Python 3.13+) by uploading images as base64 JSON via browser `FileReader`.
  2. Initial `max_tokens=256` failed on the crowded night intersection (Case 3) because Claude Haiku 5.5 needed ~798 output/thinking tokens — increased to `2048` and then `4096`.
  3. External web images saved with `.webp` extension but JPEG binary bytes triggered Anthropic HTTP 400 (`media_type` mismatch) — added `detect_image_mime_type()` using binary magic bytes and CSS word-wrapping on alerts.
  4. Initial direct-integer prompt undercounted a multi-lane highway photo (`9` instead of `14` vehicles including trucks and far-lane cars) — upgraded to *Enumerate-then-Count* (`car_items` / `motorcycle_items`), raising the count to `14` while keeping Case 1 (`3/4`) and Case 2 (`0/0`) exact.

## 6. Team Member Contributions
| Member Name | Student ID | Contribution |
| :--- | :--- | :--- |
| Nguyễn Đức Bảo Anh | 26520064 | Backend HTTP server (`app.py`), Anthropic Claude Haiku 5.5 integration, prompt engineering, Docker packaging, unit tests (`13/13`), and GitHub repository setup |
| Trương Triều Lợi | 26521127 | Single-screen Web UI (`static/index.html`), CSS styling, image preview, frontend-backend integration, and live testing |
| Nguyễn Minh Thông | 26521956 | Test case design & execution (`sample_images/`), documentation (`README.md`, report), Docker verification, and presentation slides |
