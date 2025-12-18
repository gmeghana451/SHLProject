"""
Build embeddings and FAISS index for SHL assessment recommendations.
"""

import json
import numpy as np
import faiss
import pickle
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
CATALOG_FILE = BASE_DIR / "data" / "catalog.jsonl"
INDEX_FILE = BASE_DIR / "data" / "faiss.index"
METADATA_FILE = BASE_DIR / "data" / "catalog_metadata.pkl"
MODEL_NAME = "all-MiniLM-L6-v2"

def build_index():
    """Load catalog, embed, and build FAISS index."""
    
    if not CATALOG_FILE.exists():
        print(f"Catalog file not found at {CATALOG_FILE}")
        print("Run `python scrape_shl.py` first.")
        return
    
    print(f"Loading catalog from {CATALOG_FILE}...")
    solutions = []
    with open(CATALOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                solutions.append(json.loads(line))
    
    print(f"Loaded {len(solutions)} solutions.")
    
    # Initialize embedding model
    print(f"Loading embedding model: {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    
    # Prepare texts for embedding (title + description + test type)
    texts = [
        f"{sol['title']} {sol.get('description', '')} [{sol.get('test_type', 'K')}]"
        for sol in solutions
    ]
    
    print(f"Embedding {len(texts)} items...")
    embeddings = model.encode(texts, show_progress_bar=True)
    embeddings = embeddings.astype(np.float32)
    
    # Build FAISS index
    print(f"Building FAISS index (dimension: {embeddings.shape[1]})...")
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    
    # Save index and metadata
    BASE_DIR.joinpath("data").mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    with open(METADATA_FILE, "wb") as f:
        pickle.dump(solutions, f)
    
    print(f"Saved index to {INDEX_FILE}")
    print(f"Saved metadata to {METADATA_FILE}")
    print(f"Index ready for retrieval. Use `retriever.py` to query.")

if __name__ == "__main__":
    build_index()
