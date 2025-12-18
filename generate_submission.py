"""
Generate submission CSV in the exact format required by Appendix 3.
Format: Query, Assessment_url (with each recommendation as a separate row).
"""

import csv
import json
from pathlib import Path
from retriever import get_retriever

BASE_DIR = Path(__file__).resolve().parent
TEST_QUERIES_FILE = BASE_DIR / "data" / "test_queries.csv"  # User must provide this
OUTPUT_FILE = BASE_DIR / "predictions.csv"

# Sample test queries (replace with actual from dataset)
SAMPLE_QUERIES = [
    "I am hiring for Java developers who can also collaborate effectively with my business teams.",
    "Looking to hire mid-level professionals who are proficient in Python, SQL and JavaScript.",
    "Content Writer required, expert in English and SEO",
    "I want to hire a Senior Data Analyst with 5 years of experience and expertise in Excel, Tableau, Python.",
    "Need assessments for leadership positions for C-level executives.",
    "I want to hire new graduates for a sales role in my company.",
    "ICICI Bank Assistant Admin, Experience required 0-2 years, test should be 30-40 minutes.",
    "Find me 1 hour long assessment for the below job at SHL - Software Test Engineer",
    "We're looking for a Marketing Manager who can drive brand positioning."
]

def generate_submission_csv(queries=None, output_path=None, k=10):
    """
    Generate submission CSV from test queries.
    
    Args:
        queries: List of query strings. If None, uses SAMPLE_QUERIES.
        output_path: Output file path. If None, uses predictions.csv.
        k: Max recommendations per query (default 10).
    """
    if queries is None:
        queries = SAMPLE_QUERIES
    
    if output_path is None:
        output_path = OUTPUT_FILE
    
    print(f"Generating submission CSV for {len(queries)} queries...")
    
    retriever = get_retriever()
    if not retriever.ready:
        print("Error: Retriever not ready. Run build_index.py first.")
        return
    
    # Prepare CSV rows
    rows = []
    for idx, query in enumerate(queries, 1):
        print(f"[{idx}/{len(queries)}] Processing: {query[:60]}...")
        
        # Get recommendations
        results = retriever.retrieve(query, k=k, balance_types=True)
        
        # Add one row per recommendation
        for result in results:
            rows.append({
                "Query": query,
                "Assessment_url": result["url"]
            })
        
        print(f"  -> {len(results)} recommendations")
    
    # Write CSV in exact format
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Query", "Assessment_url"], quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"\nSubmission CSV saved to {output_path}")
    print(f"Total rows: {len(rows)} (including header)")
    print(f"Format: Query, Assessment_url (quoted, UTF-8)")

if __name__ == "__main__":
    # Load actual test queries if available
    if TEST_QUERIES_FILE.exists():
        print(f"Loading test queries from {TEST_QUERIES_FILE}...")
        with open(TEST_QUERIES_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            queries = [row.get("Query", row.get("query", "")) for row in reader if row]
        print(f"Loaded {len(queries)} queries.")
    else:
        print(f"Test queries file not found. Using {len(SAMPLE_QUERIES)} sample queries.")
        queries = SAMPLE_QUERIES
    
    generate_submission_csv(queries=queries, k=10)
