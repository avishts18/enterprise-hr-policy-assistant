"""Hybrid Retrieval Pipeline combining Dense Vector, BM25 Keyword Search, and Reranking."""
from typing import List, Dict, Any, Tuple
from collections import defaultdict
from src.ingestion.document_loader import Document
from src.ingestion.vector_store import QdrantVectorStoreManager
from src.retrieval.reranker import CrossEncoderReranker
from config.settings import settings


class BM25Retriever:
    """In-memory BM25 retriever for exact keyword matching."""

    def __init__(self, documents: List[Document]):
        self.documents = documents
        self._init_bm25()

    def _init_bm25(self):
        if not self.documents:
            self.bm25 = None
            return
        try:
            from rank_bm25 import BM25Okapi
            tokenized_corpus = [doc.page_content.lower().split() for doc in self.documents]
            self.bm25 = BM25Okapi(tokenized_corpus)
        except Exception as e:
            print(f"[WARNING] rank_bm25 init error: {e}")
            self.bm25 = None

    def search(self, query: str, top_k: int = 6) -> List[Tuple[Document, float]]:
        if not self.bm25 or not self.documents:
            return []
        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)
        scored_pairs = list(zip(self.documents, scores))
        scored_pairs.sort(key=lambda x: x[1], reverse=True)
        return scored_pairs[:top_k]


class HybridRetriever:
    """Enterprise Hybrid Search combining Dense Cosine + Sparse BM25 + Reciprocal Rank Fusion + Reranking."""

    def __init__(self, vector_store: QdrantVectorStoreManager):
        self.vector_store = vector_store
        self.reranker = CrossEncoderReranker()
        self.bm25_retriever: BM25Retriever = None
        self._refresh_bm25_corpus()

    def _refresh_bm25_corpus(self):
        """Build or refresh BM25 index from indexed documents."""
        all_docs = self.vector_store.get_all_documents()
        self.bm25_retriever = BM25Retriever(all_docs)

    def reciprocal_rank_fusion(
        self,
        dense_results: List[Tuple[Document, float]],
        bm25_results: List[Tuple[Document, float]],
        k: int = 60
    ) -> List[Document]:
        """Merges two ranked lists using Reciprocal Rank Fusion (RRF)."""
        rrf_scores = defaultdict(float)
        doc_map = {}

        # Dense ranking
        for rank, (doc, _) in enumerate(dense_results):
            doc_id = doc.metadata.get("chunk_id", doc.page_content[:40])
            doc_map[doc_id] = doc
            rrf_scores[doc_id] += 1.0 / (k + rank + 1)

        # BM25 ranking
        for rank, (doc, _) in enumerate(bm25_results):
            doc_id = doc.metadata.get("chunk_id", doc.page_content[:40])
            doc_map[doc_id] = doc
            rrf_scores[doc_id] += 1.0 / (k + rank + 1)

        # Sort by merged RRF score
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        return [doc_map[doc_id] for doc_id in sorted_ids]

    def retrieve(
        self,
        query: str,
        dense_top_k: int = settings.RETRIEVAL_TOP_K_DENSE,
        bm25_top_k: int = settings.RETRIEVAL_TOP_K_BM25,
        final_top_k: int = settings.RERANK_TOP_K
    ) -> List[Tuple[Document, float]]:
        """Complete hybrid retrieval pipeline with reranking."""
        # 1. Dense retrieval
        dense_results = self.vector_store.search_dense(query, top_k=dense_top_k)

        # 2. Sparse BM25 retrieval
        if self.bm25_retriever is None or not self.bm25_retriever.documents:
            self._refresh_bm25_corpus()
            
        bm25_results = self.bm25_retriever.search(query, top_k=bm25_top_k) if self.bm25_retriever else []

        # 3. Reciprocal Rank Fusion
        candidate_docs = self.reciprocal_rank_fusion(dense_results, bm25_results)

        # 4. Neural Reranking
        reranked_results = self.reranker.rerank(query, candidate_docs, top_k=final_top_k)

        return reranked_results

