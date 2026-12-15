# Vehicle Counting — SE005 Final Project

A simple single-screen AI-powered web application that counts **cars** and **motorcycles** from a single traffic photo.

## 1. Problem & Intended User
- **Problem:** Manually counting vehicles from traffic camera snapshots or street photos is slow and error-prone.
- **Intended User:** Traffic monitors, students, or urban planners who want a quick vehicle count from one uploaded traffic photo.

## 2. Input, Model (Prompt), and Output
- **Input:** One traffic photo (`.jpg`, `.png`, or `.webp`, max 5 MB).
- **Model:** Pretrained Vision-Language Model (Anthropic Claude Messages API, default `claude-haiku-5-5`).
- **Prompt Instruction:** Instructs the VLM to act as a traffic image analyzer, count only clearly visible `cars` (sedans, SUVs, vans, taxis, pickup trucks) and `motorcycles` (motorbikes, scooters), ignore pedestrians/bicycles/large buses, and return strict JSON:
  `{"cars": <int>, "motorcycles": <int>, "notes": "<1-sentence observation>"}`.
- **Output:** Number of cars, number of motorcycles, total vehicles, and a brief observation note.

## 3. Flow
```text
[User uploads 1 traffic photo]
        │
        ▼
[Browser sends base64 image to POST /api/count]
        │
        ▼
[Backend validates image & calls Anthropic Claude Haiku 5.5 with Prompt]
        │
        ▼
[Backend parses JSON -> returns {cars, motorcycles, total, notes}]
        │
        ▼
[Web UI displays vehicle counts]
```

## 4. Run Locally (Python 3.11+)

### Option A: With real Anthropic API key
Windows PowerShell:
```powershell
$env:ANTHROPIC_API_KEY="YOUR_API_KEY"
python app.py
```
*(Or paste `ANTHROPIC_API_KEY=...` into a local `.env` file.)*
Then open http://localhost:8000

### Option B: Quick UI test without API key (Demo Mode)
```powershell
python app.py --demo
```
*(Demo Mode returns placeholder numbers derived from image size so you can test the web interface offline before adding an API key.)*

## 5. Run with Docker

Build image:
```powershell
docker build -t vehicle-counting-app .
```

Run container with your API key:
```powershell
docker run --rm -p 8000:8000 -e ANTHROPIC_API_KEY="YOUR_API_KEY" vehicle-counting-app
```

Or run in Demo Mode inside Docker:
```powershell
docker run --rm -p 8000:8000 -e DEMO_MODE=1 vehicle-counting-app
```

## 6. Run Unit Tests & 3 Sample Test Cases
```powershell
python -m unittest discover -s tests -v
```

Run the 3 sample traffic photos in `sample_images/` (for your SE005 report table):
```powershell
$env:ANTHROPIC_API_KEY="YOUR_API_KEY"
python run_test_cases.py
```
