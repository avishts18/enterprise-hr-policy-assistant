"""Semantic Caching layer to drastically reduce latency and LLM API costs."""
from typing import Optional, Dict, Any, List, Tuple
import numpy as np
from src.ingestion.vector_store import EmbeddingModel
from config.settings import settings


class SemanticCache:
    """Vector-based Semantic Cache for frequent HR inquiries."""

    def __init__(self, similarity_threshold: float = settings.SEMANTIC_CACHE_SIMILARITY_THRESHOLD):
        self.similarity_threshold = similarity_threshold
        self.embedder = EmbeddingModel()
        self.cache_entries: List[Dict[str, Any]] = []

    def lookup(self, query: str) -> Optional[Tuple[str, List[str], float]]:
        """Searches cache for a semantically equivalent previous query.
        
        Returns:
            Tuple of (cached_answer, citations, similarity_score) if hit, else None.
        """
        if not self.cache_entries:
            return None

        q_vec = np.array(self.embedder.encode([query])[0])
        norm_q = np.linalg.norm(q_vec) or 1.0

        best_score = -1.0
        best_entry = None

        for entry in self.cache_entries:
            e_vec = np.array(entry["vector"])
            norm_e = np.linalg.norm(e_vec) or 1.0
            score = float(np.dot(q_vec, e_vec) / (norm_q * norm_e))
            if score > best_score:
                best_score = score
                best_entry = entry

        if best_entry and best_score >= self.similarity_threshold:
            print(f"[CACHE HIT] Semantic match found (Score: {best_score:.4f}) for query: '{query}'")
            return best_entry["answer"], best_entry["citations"], best_score

        return None

    def store(self, query: str, answer: str, citations: List[str]):
        """Stores query, vector embedding, answer, and citations into the cache."""
        # Fix 2: Never cache error messages, security blocks, or empty answers
        if not answer or not answer.strip():
            return
        if answer.startswith("🛡️") or answer.startswith("ℹ️") or answer.startswith("⚠️"):
            return
        if "This specific information is not mentioned" in answer:
            return

        vec = self.embedder.encode([query])[0]
        self.cache_entries.append({
            "query": query,
            "vector": vec,
            "answer": answer,
            "citations": citations
        })
        print(f"[CACHE STORE] Stored query into semantic cache. Total cached items: {len(self.cache_entries)}")

    def clear(self):
        """Clears the semantic cache."""
        self.cache_entries.clear()

