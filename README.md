# SHL Assessment Recommendation System

Intelligent recommendation system for SHL assessments using RAG (Retrieval-Augmented Generation) with FAISS + sentence-transformers.

## Setup

1. **Create virtual environment** (already done):
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

2. **Install dependencies**:
```powershell
pip install -r requirements.txt
pip install beautifulsoup4 requests
```

## Pipeline

### Step 1: Scrape SHL Catalog
```powershell
python scrape_shl.py
```
- Fetches Individual Test Solutions from SHL.com
- Excludes pre-packaged solutions
- Saves to `data/catalog.jsonl` (~377+ assessments)

### Step 2: Build Embeddings + Index
```powershell
python build_index.py
```
- Embeds catalog with `all-MiniLM-L6-v2`
- Builds FAISS index for fast retrieval
- Saves `data/faiss.index` and `data/catalog_metadata.pkl`

### Step 3: Run API
```powershell
python app.py
```
- Starts Flask server on http://127.0.0.1:5000
- Endpoints:
  - `GET /health` → {"status": "ok"}
  - `POST /recommend` → recommends assessments

### Step 4: Generate Submission CSV
```powershell
python generate_submission.py
```
- Reads test queries from `data/test_queries.csv`
- Generates `predictions.csv` in required format (Query, Assessment_url)

## API Usage

**Health check**:
```powershell
curl http://127.0.0.1:5000/health
```

**Recommend** (POST):
```powershell
curl.exe -X POST http://127.0.0.1:5000/recommend -H "Content-Type: application/json" -d '{\"query\":\"Java developer with teamwork skills\",\"k\":10}'
```

Or use PowerShell:
```powershell
$body = @{ query = "Java developer with teamwork skills"; k = 10 } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5000/recommend -Method Post -Body $body -ContentType "application/json"
```

## Features

- ✅ Scrapes SHL catalog (individual test solutions only)
- ✅ Embeddings + FAISS vector search
- ✅ K/P balancing (Knowledge & Skills vs Personality & Behavior)
- ✅ Returns 1-10 recommendations per query
- ✅ Submission CSV in exact required format

## File Structure

```
backend/
├── app.py                    # Flask API
├── scrape_shl.py            # SHL catalog scraper
├── build_index.py           # Embeddings + FAISS index builder
├── retriever.py             # Retrieval module (embeddings + search)
├── generate_submission.py   # Submission CSV generator
├── requirements.txt         # Dependencies
├── data/
│   ├── catalog.jsonl        # Scraped assessments
│   ├── faiss.index          # FAISS index
│   ├── catalog_metadata.pkl # Assessment metadata
│   └── test_queries.csv     # Test queries (user-provided)
└── predictions.csv          # Submission output
```

## Next Steps

1. Run scraper → build index → test API
2. Evaluate on train set (compute Recall@10)
3. Deploy API (Render/Railway) + push to GitHub
4. Build minimal web UI (Vercel)

## Notes

- Browser GET requests to `/recommend` will fail (405) — use POST only.
- The retriever lazy-loads on first `/recommend` call.
- K/P balancing interleaves knowledge (K) and personality (P) assessments.

## Deployment

- API: Railway/Render (free tier)
- Frontend: Vercel (static)
- GitHub: Push all code (experiments + eval)

---
**Author**: SHL GenAI Assessment Submission
**Date**: December 17, 2025
