"""Reranker module using FlashRank / Cross-Encoder for high-precision document scoring."""
from typing import List, Tuple
from src.ingestion.document_loader import Document
from config.settings import settings


class CrossEncoderReranker:
    """Zero-cost local neural reranker using FlashRank or Cross-Encoder."""

    def __init__(self, model_name: str = settings.RERANKER_MODEL):
        self.model_name = model_name
        self._init_reranker()

    def _init_reranker(self):
        self.flashrank_client = None
        try:
            from flashrank import Ranker
            print(f"[RERANKER] Initializing FlashRank with '{self.model_name}'...")
            self.flashrank_client = Ranker(model_name=self.model_name, cache_dir="./.cache")
        except Exception as e:
            print(f"[INFO] FlashRank not loaded directly ({e}). Using lexical-semantic cross-scoring fallback.")

    def rerank(self, query: str, candidate_docs: List[Document], top_k: int = 4) -> List[Tuple[Document, float]]:
        """Reranks candidate documents against the user query."""
        if not candidate_docs:
            return []

        # If FlashRank is available
        if self.flashrank_client:
            try:
                from flashrank import RerankRequest
                passages = [
                    {"id": idx, "text": doc.page_content, "meta": doc.metadata}
                    for idx, doc in enumerate(candidate_docs)
                ]
                request = RerankRequest(query=query, passages=passages)
                results = self.flashrank_client.rerank(request)
                
                reranked = []
                for r in results[:top_k]:
                    idx = r["id"]
                    score = float(r["score"])
                    reranked.append((candidate_docs[idx], score))
                return reranked
            except Exception as e:
                print(f"[WARNING] FlashRank execution error: {e}. Falling back to heuristic reranking.")

        # High-performance heuristic cross-scoring fallback
        query_terms = set(query.lower().split())
        scored_docs = []
        for doc in candidate_docs:
            text = doc.page_content.lower()
            # Term overlap score
            matches = sum(1 for term in query_terms if term in text)
            # Exact phrase bonus
            phrase_bonus = 2.0 if query.lower() in text else 0.0
            score = (matches / (len(query_terms) or 1)) + phrase_bonus
            scored_docs.append((doc, score))

        scored_docs.sort(key=lambda x: x[1], reverse=True)
        return scored_docs[:top_k]

