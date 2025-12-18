from flask import Flask, jsonify, request
import pandas as pd
import csv
from pathlib import Path
from retriever import get_retriever
from flask_cors import CORS


app = Flask(__name__)
CORS(app) 
# ---------------- PATH SETUP ----------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
EXCEL_PATH = DATA_DIR / "Gen_AI Dataset.xlsx"
CSV_PATH = BASE_DIR / "predictions.csv"

# ---------------- LOAD EXCEL SAFELY ----------------
if EXCEL_PATH.exists():
    df = pd.read_excel(EXCEL_PATH)
else:
    df = pd.DataFrame()
    print("⚠️ Excel file not found:", EXCEL_PATH)

# ---------------- LOAD RETRIEVER ONCE ----------------
retriever = get_retriever()

# ---------------- ROUTES ----------------
@app.route("/")
def home():
    return "API is running"

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

# ---------------- RECOMMEND API ----------------
@app.route("/recommend", methods=["POST"])
def recommend_api():
    body = request.get_json(silent=True) or {}
    query = body.get("query", "").strip()
    k = body.get("k", 10)

    try:
        k = int(k)
    except Exception:
        k = 10

    k = max(1, min(10, k))

    if not retriever.ready:
        return jsonify({
            "error": "Retriever not ready. Run build_index.py first.",
            "query": query,
            "count": 0,
            "results": []
        }), 503

    results = retriever.retrieve(query, k=k, balance_types=True)

    formatted_results = [
        {
            "assessment_name": r["title"],
            "url": r["url"],
            "test_type": r.get("test_type", "K"),
            "score": r.get("score", 0.0)
        }
        for r in results
    ]

    return jsonify({
        "query": query,
        "count": len(formatted_results),
        "results": formatted_results
    })

# ---------------- TEST / CSV GENERATION ----------------
@app.route("/test")
def test():
    if df.empty:
        return jsonify({
            "error": "Excel data not loaded",
            "count": 0,
            "results": []
        }), 500

    force = request.args.get("force", "0") in ("1", "true", "True")

    if force or not CSV_PATH.exists():
        name_series = (
            df.iloc[:, 0]
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .str.slice(0, 80) + "..."
        )

        url_series = df.iloc[:, 1].astype(str).str.strip()

        results_df = pd.DataFrame({
            "assessment_name": name_series,
            "url": url_series
        })

        results_df = results_df.drop_duplicates(subset=["url"])
        results_df = results_df.sort_values("assessment_name").reset_index(drop=True)

        results_df.to_csv(
            CSV_PATH,
            index=False,
            encoding="utf-8",
            quoting=csv.QUOTE_ALL
        )

        return jsonify({
            "status": "created",
            "count": len(results_df),
            "results": results_df.to_dict(orient="records")
        })

    else:
        results_df = pd.read_csv(CSV_PATH)
        return jsonify({
            "status": "existing",
            "count": len(results_df),
            "results": results_df.to_dict(orient="records")
        })

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
