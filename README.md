# Recipe Information Retrieval (Flask + NLP)

A lightweight Information Retrieval web app that searches uploaded recipe PDFs using TF-IDF + cosine similarity, with filename-aware matching and typo-tolerant fallback.

## What This Project Does

- Loads PDF files from the documents folder.
- Extracts and normalizes text from each PDF.
- Builds a TF-IDF index for query matching.
- Returns ranked results with:
  - Document title
  - Relevance score
  - Query occurrence count
- Supports title/name retrieval and close misspellings (example: panner -> paneer).

## Tech Stack

- Python
- Flask
- PyPDF2
- scikit-learn
- HTML/CSS/Vanilla JavaScript

## Project Structure

- app.py
- requirements.txt
- documents/
- templates/index.html
- static/style.css

## Setup (Windows PowerShell)

1. Open terminal and move to project folder

   cd "C:\Users\hippa\OneDrive\Desktop\Participative learning"

2. Create virtual environment (first time only)

   py -3.14 -m venv .venv

3. Activate virtual environment

   & ".\.venv\Scripts\Activate.ps1"

4. Install dependencies

   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt

5. Run the app

   python app.py

6. Open in browser

   http://127.0.0.1:5000

## Quick Health Checks

In a second terminal (while app is running):

- HTTP status check

  try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000).StatusCode } catch { $_.Exception.Message }

  Expected: 200

- Port check

  $resp = Test-NetConnection -ComputerName 127.0.0.1 -Port 5000 -WarningAction SilentlyContinue; if ($resp.TcpTestSucceeded) { 'UP' } else { 'DOWN' }

  Expected: UP

## How To Use

1. Place recipe PDFs in documents/.
2. Start the app.
3. Enter a dish name or phrase in the search box.
4. Click Retrieve Documents.

## API

### POST /search

Request body:

{
  "query": "paneer"
}

Response:

[
  {
    "title": "paneer butter masala.pdf",
    "score": 0.95,
    "occurrences": 3
  }
]

## Notes

- Frontend and backend run together from Flask (no npm run dev needed).
- If UI changes do not appear, hard refresh browser with Ctrl+F5.
- If dependencies fail to install, confirm requirements.txt exists in the current folder.

## Stop Server

Press Ctrl + C in the terminal running app.py.
