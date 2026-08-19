# 🧾 AI-Powered Expense & Receipt Scanner

A Flutter mobile app that photographs receipts and automatically extracts vendor, amount, date, and spending category using OCR and a local LLM — paired with a FastAPI + SQLite backend for storage and spending analytics.

## 📋 Table of Contents

- [What is This Project?](#what-is-this-project)
- [Why Flutter + AI Together](#why-flutter--ai-together)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Key Concepts](#key-concepts)
- [API Endpoints](#api-endpoints)
- [Real Debugging Journey](#real-debugging-journey)
- [Demo](#demo)
- [Setup and Installation](#setup-and-installation)
- [How to Run](#how-to-run)
- [Project Workflow](#project-workflow)
- [Limitations](#limitations)

## 🎯 What is This Project?

Manually logging expenses is tedious — nobody wants to type out every receipt line by line. This app removes that friction: point your phone camera at a receipt, and the app reads it for you.

| Step | What Happens |
|------|--------------|
| 1. Photograph a receipt | Flutter camera/gallery picker |
| 2. Crop, straighten & enhance | OpenCV preprocessing pipeline |
| 3. Extract text | Tesseract OCR |
| 4. Parse structured data | Regex (amount, date) + local LLM (vendor name) |
| 5. Categorize | Keyword matching + LLM fallback |
| 6. Review & edit | User confirms before anything is saved |
| 7. Track spending | Category breakdown + running totals |

## 📱 Why Flutter + AI Together

Most AI portfolio projects stop at a backend demo. This one goes further — the AI capability is delivered through a real, installable mobile app, the same way a production fintech feature would ship. It combines two skill sets that rarely show up together in one candidate: production Flutter development (camera handling, state management, offline-friendly UX) and an AI/ML pipeline (OCR, LLM-based extraction, classification) — built and wired together end-to-end by the same person.

## 📁 Project Structure

```
receipt_scanner/
├── backend/
│   ├── src/
│   │   ├── ocr_processor.py     # Image preprocessing + Tesseract OCR
│   │   ├── extractor.py         # Regex + LLM-based field extraction
│   │   ├── categorizer.py       # Keyword + LLM-based categorization
│   │   └── database.py          # SQLite storage + analytics queries
│   ├── api/
│   │   └── main.py               # FastAPI endpoints
│   └── requirements.txt
└── flutter_app/
    ├── lib/
    │   ├── screens/
    │   │   ├── camera_screen.dart
    │   │   ├── review_screen.dart
    │   │   └── expenses_list_screen.dart
    │   ├── models/
    │   │   └── expense.dart
    │   ├── services/
    │   │   └── api_service.dart
    │   ├── providers/
    │   │   └── expense_provider.dart
    │   └── main.dart
    └── pubspec.yaml
```

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Mobile Framework | Flutter, Riverpod | Camera capture, state management, UI |
| OCR Engine | Tesseract | Text extraction from receipt images |
| Image Preprocessing | OpenCV | Background cropping, orientation correction, deskewing, contrast enhancement |
| LLM | LLaMA3 (via Ollama) | Vendor name extraction, category fallback |
| API Framework | FastAPI | REST API |
| Database | SQLite | Expense storage + analytics |

## 🔑 Key Concepts

### Image Preprocessing Pipeline

Real receipt photos are messy — tilted, sideways, photographed against a busy background, poorly lit. Before OCR ever runs, the image goes through several stages, in order:

```python
img = _crop_to_receipt(img)              # removes background clutter around the receipt
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
gray = _correct_orientation(gray)        # auto-rotates sideways/upside-down photos
contrast_enhanced = _enhance_contrast(gray)  # CLAHE — boosts faded text
denoised = cv2.fastNlMeansDenoising(contrast_enhanced, h=10)
deskewed = _deskew(denoised)             # straightens small tilts
thresh = cv2.adaptiveThreshold(deskewed, ...)  # handles uneven lighting
```

**Background cropping** detects the receipt's bright, roughly rectangular paper region and crops out everything else — tables, hands, patterned backgrounds — before OCR sees it. **Orientation correction** uses Tesseract's own orientation detection (OSD) to auto-rotate photos taken sideways or upside-down, which turned out to be the single biggest accuracy fix during testing (see Real Debugging Journey below). **CLAHE** (Contrast Limited Adaptive Histogram Equalization) boosts local contrast without blowing out already-bright regions — important for faded thermal-paper receipts.

### Hybrid Extraction: Regex + LLM

Not every field is extracted the same way, and that's deliberate:

- **Amount and date** — extracted with regex. These follow predictable, structured formats, so regex is faster and more reliable than an LLM call. The amount pattern specifically checks for "grand total" before falling back to a generic "total" match, since many receipts list an item-level "Total" column header before the actual grand total further down.
- **Vendor name** — extracted with an LLM. Vendor names appear in wildly inconsistent formats and positions across different receipts, making them a poor fit for rigid pattern matching.

```python
AMOUNT_PATTERNS = [
    r"grand total[:\s]*(?:rs\.?|pkr|\$)?\s*([\d,]+\.?\d{0,2})",
    r"(?:total|amount due|balance due)[:\s]*(?:rs\.?|pkr|\$)?\s*([\d,]+\.?\d{0,2})",
]
```

Amount matching also supports Rs./PKR-prefixed and decimal-free formats (e.g. "Grand Total 1532"), not just USD-style "$12.34" — important for real receipts outside the US.

### Fast-Path Categorization

Categorization checks vendor keywords first, and only falls back to an LLM call when nothing matches:

```python
def categorize(self, vendor: str, raw_text: str) -> str:
    keyword_result = self._keyword_match(vendor)
    if keyword_result:
        return keyword_result
    # Only reaches the LLM when keyword matching is inconclusive
    ...
```

This keeps the common case fast and avoids unnecessary model calls for obvious matches like "Walmart" → Groceries. When vendor extraction is uncertain, the LLM fallback can still reasonably infer a category from the item list itself (e.g. groceries and toiletries → "Groceries," even without a confidently identified store name).

### Human Review Before Saving

Nothing is saved automatically. Every scan lands on an editable review screen — the AI extraction is a starting point, not the final word, since OCR and LLM extraction can both make mistakes on a messy real-world photo.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|--------------|
| GET | `/` | Root — confirms API is running |
| GET | `/health` | Health check + model load status |
| POST | `/scan` | Upload a receipt image, returns extracted (unsaved) data |
| POST | `/expenses` | Confirm and save a reviewed expense |
| GET | `/expenses` | List saved expenses, optionally filtered by category |
| PUT | `/expenses/{id}` | Edit a saved expense |
| DELETE | `/expenses/{id}` | Delete an expense |
| GET | `/analytics/by-category` | Total spend per category |
| GET | `/analytics/by-month` | Total spend per month |

### Example — Scan a Receipt

```python
import requests

with open("receipt.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/scan",
        files={"file": f}
    )
print(response.json())
```

### Example Response

```json
{
  "vendor": "Markaz",
  "amount": 1532.0,
  "date": "2026-08-18",
  "category": "Groceries",
  "raw_text": "1-10 Markaz ISB\nNTN D389505-3...\nGrand Total 1532\n..."
}
```

## 🐛 Real Debugging Journey

Getting this running end-to-end (backend + Flutter + mobile device + real-world receipts) surfaced several genuine issues, each isolated and fixed one at a time:

**Issue 1 — Dart SDK not configured in PyCharm**
The Flutter plugin's "Enable Dart support" checkbox was unchecked in Settings, even though the Dart SDK path itself was correctly detected.
**Fix:** enabled Dart support explicitly under Languages & Frameworks → Dart.

**Issue 2 — Missing platform scaffolding**
The Flutter project initially had only `lib/` and `pubspec.yaml` — no `android/` folder — so running on a physical device failed with "AndroidManifest.xml could not be found."
**Fix:** ran `flutter create .` in the project root to generate the missing platform-specific folders without touching existing Dart source files.

**Issue 3 — "File must be an image" on upload**
`http.MultipartFile.fromPath()` didn't set an explicit content-type, so the backend's image-type validation rejected the upload.
**Fix:** explicitly set `contentType: MediaType('image', 'jpeg')` on the multipart file upload.

**Issue 4 — Physical device networking**
`10.0.2.2` (the special address an Android emulator uses to reach the host machine) doesn't work from a real phone — it needs the PC's actual local network IP address, plus both devices on the same WiFi and a Windows Firewall exception for the port.
**Fix:** found the PC's IPv4 address via `ipconfig` and updated `apiBaseUrl` accordingly.

**Issue 5 — Real photos returning "Unknown Vendor" / $0.00**
The most significant bug: real phone photos of physical receipts consistently extracted nothing, while clean synthetic test images worked perfectly. Isolating each pipeline stage individually (testing OCR directly via CLI, then the full `/scan` endpoint via curl, bypassing the Flutter app entirely) revealed the actual root cause: **the photos were rotated 90 degrees**, and the preprocessing pipeline's deskew step only corrected small tilts, not full sideways rotation.
**Fix:** added orientation detection using Tesseract's built-in OSD (orientation and script detection), which auto-rotates 90/180/270-degree rotated images before OCR runs.

**Issue 6 — Background noise degrading OCR on cluttered surfaces**
Even after fixing orientation, receipts photographed against a patterned background (e.g. fabric) produced OCR output full of garbled noise mixed in with the real text, since Tesseract was trying to read the background pattern as text.
**Fix:** added a cropping step that detects the receipt's bright, roughly rectangular paper region via thresholding and contour detection, and crops to just that area before any further processing.

**Issue 7 — Wrong amount matched due to regex ordering**
The amount regex matched the first "Total" occurrence in the text — which was often an item-level column header appearing before the real "Grand Total" further down the receipt.
**Fix:** reordered the pattern list to check for "grand total" specifically before falling back to a generic "total" match.

**Lesson:** isolating each stage of a pipeline independently (raw OCR output → full API response via curl → full Flutter app) was what actually found the real bugs — testing only end-to-end through the mobile app made it impossible to tell whether a failure was in image capture, upload, OCR, or extraction. Testing each layer in isolation turned a confusing "it just doesn't work" into several specific, fixable root causes.

## 🎬 Demo

https://github.com/user-attachments/assets/33233488-5c23-4087-9a00-b9571e7e84a8

## ⚙️ Setup and Installation

### Prerequisites

- Python 3.11
- Flutter SDK (stable channel)
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) installed
- [Ollama](https://ollama.com) installed and running locally

### Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

ollama pull llama3
```

### Flutter Setup

```bash
cd flutter_app
flutter pub get
```

Update `lib/services/api_service.dart` with your machine's local IP if testing on a physical device (find it via `ipconfig`); `10.0.2.2` only works for an Android emulator.

## 🚀 How to Run

**1. Start Ollama (terminal 1):**
```bash
ollama serve
```

**2. Start the API (terminal 2):**
```bash
cd backend
python api/main.py
```

**3. Run the Flutter app (terminal 3):**
```bash
cd flutter_app
flutter run -d <device-id>
```

Select your device/emulator, then use **Scan Receipt** to photograph or select a receipt image.

## 🔄 Project Workflow

```
Receipt photo (Flutter camera/gallery)
      │
      ▼
Background Cropping — isolates the receipt from clutter
      │
      ▼
Orientation Correction — auto-rotates sideways/upside-down photos
      │
      ▼
Image Enhancement — CLAHE, denoise, deskew, adaptive threshold
      │
      ▼
OCR Text Extraction — Tesseract
      │
      ▼
Field Extraction — regex (amount, date) + LLaMA3 (vendor)
      │
      ▼
Categorization — keyword match, LLM fallback
      │
      ▼
Review Screen — user confirms or edits
      │
      ▼
Saved to SQLite
      │
      ▼
Expense List + Category Analytics
```

## ⚠️ Limitations

- **Stylized logo fonts are hard to read.** Vendor names in decorative or heavily stylized logo typography (common in retail receipt headers) can fail to extract correctly, even with clean, properly-oriented, background-cropped images — this is a known general OCR limitation, not specific to this pipeline. The review screen lets the user correct this in seconds, so the system degrades gracefully rather than silently guessing wrong.
- OCR accuracy still depends on overall photo quality — very blurry or heavily crumpled receipts will produce incomplete extraction, which is why the review step is mandatory rather than optional.
- Date parsing assumes common formats and doesn't resolve locale ambiguity (DD/MM/YYYY vs MM/DD/YYYY) or recover cleanly from OCR errors within the date string itself.
- Runs entirely on local CPU inference (Tesseract + Ollama), which is slower than a hosted API-based OCR/LLM service would be — full scan + extraction can take up to a minute or two depending on hardware.
- Category keyword list is a starting set — real-world use would need it expanded significantly, or trained on real labeled spending data.

## 📜 License

This project is licensed under the MIT License.

## 👤 Author

**Hasan Javed** — Flutter Developer transitioning into AI/ML Engineering
[GitHub](https://github.com/hasanjaved180598)

---

*Point, shoot, and let the AI do the typing. 🧾📸*
