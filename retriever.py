"""
Retriever module for SHL assessment recommendations using FAISS + embeddings.
Handles query embedding, retrieval, and K/P balancing.
"""

import json
import numpy as np
import faiss
import pickle
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "data" / "faiss.index"
METADATA_FILE = BASE_DIR / "data" / "catalog_metadata.pkl"
MODEL_NAME = "all-MiniLM-L6-v2"

class Retriever:
    def __init__(self):
        self.model = None
        self.index = None
        self.solutions = None
        self.ready = False
        self.load()
    
    def load(self):
        """Load index and metadata."""
        try:
            if not INDEX_FILE.exists() or not METADATA_FILE.exists():
                print(f"Index not found. Run `python build_index.py` first.")
                return False
            
            print(f"Loading FAISS index from {INDEX_FILE}...")
            self.index = faiss.read_index(str(INDEX_FILE))
            
            print(f"Loading metadata from {METADATA_FILE}...")
            with open(METADATA_FILE, "rb") as f:
                self.solutions = pickle.load(f)
            
            print(f"Loading embedding model: {MODEL_NAME}...")
            self.model = SentenceTransformer(MODEL_NAME)
            
            self.ready = True
            print(f"Retriever ready. {len(self.solutions)} solutions indexed.")
            return True
        
        except Exception as e:
            print(f"Error loading retriever: {e}")
            return False
    
    def retrieve(self, query, k=10, balance_types=True):
        """
        Retrieve top-k relevant assessments.
        
        Args:
            query: Natural language query or JD text
            k: Number of results (1-10)
            balance_types: If True, balance K (knowledge) and P (personality) types
        
        Returns:
            List of dicts with title, url, test_type, score
        """
        if not self.ready:
            return []
        
        k = max(1, min(10, k))
        
        try:
            # Embed query
            query_embedding = self.model.encode([query], show_progress_bar=False)
            query_embedding = query_embedding.astype(np.float32)
            
            # Search FAISS index (retrieve more than k to allow for balancing)
            retrieve_k = min(len(self.solutions), k * 2)
            distances, indices = self.index.search(query_embedding, retrieve_k)
            
            # Build results
            results = []
            for idx, distance in zip(indices[0], distances[0]):
                sol = self.solutions[int(idx)]
                results.append({
                    "title": sol["title"],
                    "url": sol["url"],
                    "test_type": sol.get("test_type", "K"),
                    "score": float(distance),
                    "description": sol.get("description", "")
                })
            
            # Balance K/P if requested
            if balance_types and len(results) > 1:
                results = self._balance_types(results, k)
            else:
                results = results[:k]
            
            return results
        
        except Exception as e:
            print(f"Error retrieving: {e}")
            return []
    
    def _balance_types(self, results, k):
        """Balance knowledge (K) and personality (P) types in results."""
        k_items = [r for r in results if r["test_type"] == "K"]
        p_items = [r for r in results if r["test_type"] == "P"]
        
        # Interleave K and P for balanced results
        balanced = []
        k_idx, p_idx = 0, 0
        
        while len(balanced) < k and (k_idx < len(k_items) or p_idx < len(p_items)):
            if k_idx < len(k_items):
                balanced.append(k_items[k_idx])
                k_idx += 1
            if len(balanced) < k and p_idx < len(p_items):
                balanced.append(p_items[p_idx])
                p_idx += 1
        
        return balanced[:k]

# Global retriever instance
_retriever = None

def get_retriever():
    """Lazy-load the global retriever."""
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    # If previously initialized but not ready (e.g., index was built later),
    # attempt to load again so the API doesn't require a restart.
    elif not _retriever.ready:
        _retriever.load()
    return _retriever
