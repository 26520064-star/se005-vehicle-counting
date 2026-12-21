# Vehicle Counting — SE005 Final Project

A simple single-screen AI-powered web application that counts **cars** and **motorcycles** from a single traffic photo.

## Team Members
| No. | Full Name | Student ID |
| :--- | :--- | :--- |
| 1 | Nguyễn Đức Bảo Anh | 26520064 |
| 2 | Trương Triều Lợi | 26521127 |
| 3 | Nguyễn Minh Thông | 26521956 |

## 1. Problem & Intended User
- **Problem:** Manually counting vehicles from traffic camera snapshots or street photos is slow and error-prone.
- **Intended User:** Traffic monitors, students, or urban planners who want a quick vehicle count from one uploaded traffic photo.

## 2. Input, Model (Prompt), and Output
- **Input:** One traffic photo (`.jpg`, `.png`, or `.webp`, max 5 MB).
- **Model:** Pretrained Vision-Language Model (Anthropic Claude Messages API, default `claude-haiku-5-5`).
- **Prompt Instruction:** Instructs the VLM to scan the photo systematically top-to-bottom and left-to-right across all lanes, enumerate every visible four-wheeled motor vehicle (`car_items`) and two-wheeled motor vehicle (`motorcycle_items`), exclude bicycles/pedestrians, and return strict JSON:
  `{"car_items": [...], "motorcycle_items": [...], "cars": <int>, "motorcycles": <int>, "notes": "<1-sentence observation>"}`.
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

## 4. Run on Any Machine (Quick Start)

Clone the repository first:
```bash
git clone https://github.com/26520064-star/se005-vehicle-counting.git
cd se005-vehicle-counting
```

### Option A: Run with Python 3.11+ (Real Anthropic API key)
- **Windows PowerShell:**
  ```powershell
  $env:ANTHROPIC_API_KEY="YOUR_API_KEY"
  python app.py
  ```
- **macOS / Linux:**
  ```bash
  export ANTHROPIC_API_KEY="YOUR_API_KEY"
  python3 app.py
  ```
*(Or create a local `.env` file containing `ANTHROPIC_API_KEY=YOUR_API_KEY`.)*  
Then open http://localhost:8000 (or set `PORT=8080` if port `8000` is already in use).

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

## 6. Access from Another Device (Optional)
- **Same Wi-Fi / LAN:** Run with `HOST=0.0.0.0` (the default in `app.py` and Docker), find the host machine's IPv4 address (`ipconfig` on Windows / `ifconfig` on macOS/Linux), allow the port through the firewall, and open `http://<HOST_IP>:8000` from another laptop or phone on the same Wi-Fi.
- **Public URL (Render Free Docker Deploy):** Connect this GitHub repo at https://render.com -> **New Web Service** -> Runtime **Docker** -> add Environment Variables `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL=claude-haiku-5-5` -> Deploy.

## 7. Run Unit Tests & 3 Sample Test Cases
```powershell
python -m unittest discover -s tests -v
```

Run the 3 sample traffic photos in `sample_images/` (for your SE005 report table):
```powershell
$env:ANTHROPIC_API_KEY="YOUR_API_KEY"
python run_test_cases.py
```
