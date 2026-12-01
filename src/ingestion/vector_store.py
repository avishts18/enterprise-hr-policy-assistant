"""Qdrant Vector Store and Embedding Pipeline for Enterprise RAG."""
import os
from typing import List, Dict, Any, Optional, Tuple
from src.ingestion.document_loader import Document
from config.settings import settings

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct
    QDRANT_INSTALLED = True
except ImportError:
    QDRANT_INSTALLED = False
    QdrantClient = None
    Distance = None
    VectorParams = None
    PointStruct = None


class EmbeddingModel:
    """Zero-cost local embedding model with fallback support."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingModel, cls).__new__(cls)
            cls._instance._init_model()
        return cls._instance

    def _init_model(self):
        try:
            from sentence_transformers import SentenceTransformer
            print(f"[EMBEDDINGS] Loading local SentenceTransformer '{settings.EMBEDDING_MODEL}'...")
            self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
            self.dimension = settings.EMBEDDING_DIMENSION
        except Exception as e:
            print(f"[WARNING] Local SentenceTransformer unavailable ({e}). Using deterministic mock embedding.")
            self.model = None
            self.dimension = settings.EMBEDDING_DIMENSION

    def encode(self, texts: List[str]) -> List[List[float]]:
        if self.model is not None:
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return embeddings.tolist()
        else:
            # Deterministic hash-based normalized vector fallback
            import hashlib
            import math
            results = []
            for t in texts:
                vec = []
                for i in range(self.dimension):
                    h = int(hashlib.sha256(f"{t}_{i}".encode()).hexdigest(), 16) % 10000
                    vec.append((h / 5000.0) - 1.0)
                norm = math.sqrt(sum(x * x for x in vec)) or 1.0
                results.append([x / norm for x in vec])
            return results


class QdrantVectorStoreManager:
    """Enterprise Qdrant Client Wrapper handling Local, Memory, or Cloud deployments."""

    _client_cache: Dict[str, Any] = {}

    def __init__(self):
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedder = EmbeddingModel()
        self._in_memory_records: List[Dict[str, Any]] = []
        if QDRANT_INSTALLED:
            self.client = self._initialize_client()
            self._ensure_collection()
        else:
            print("[QDRANT NOTICE] 'qdrant-client' not installed. Running in resilient zero-dependency in-memory mode.")
            self.client = None
            self._auto_seed_sample_docs()

    def _auto_seed_sample_docs(self):
        """Auto-seed sample policies if in-memory list is empty."""
        try:
            from src.ingestion.document_loader import MultiFormatDocumentLoader
            from src.ingestion.chunker import PolicyChunker
            sample_dir = "./data/sample_policies"
            if os.path.exists(sample_dir):
                loader = MultiFormatDocumentLoader()
                docs = loader.load_directory(sample_dir)
                if docs:
                    chunker = PolicyChunker()
                    chunks = chunker.chunk_documents(docs)
                    self.upsert_documents(chunks)
        except Exception as e:
            print(f"[SEED NOTICE] Auto-seed skipped: {e}")

    def _initialize_client(self) -> Any:
        mode = settings.QDRANT_MODE.lower()
        if mode == "cloud" and settings.QDRANT_URL:
            cache_key = f"cloud:{settings.QDRANT_URL}"
            if cache_key not in self._client_cache:
                print(f"[QDRANT] Connecting to Qdrant Cloud at {settings.QDRANT_URL}")
                self._client_cache[cache_key] = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
            return self._client_cache[cache_key]
        elif mode == "memory":
            cache_key = "memory"
            if cache_key not in self._client_cache:
                print("[QDRANT] Initializing in-memory Qdrant instance")
                self._client_cache[cache_key] = QdrantClient(":memory:")
            return self._client_cache[cache_key]
        else:
            local_path = os.path.abspath(settings.QDRANT_LOCAL_PATH)
            cache_key = f"local:{local_path}"
            if cache_key not in self._client_cache:
                os.makedirs(local_path, exist_ok=True)
                try:
                    print(f"[QDRANT] Initializing persistent local Qdrant at '{local_path}'")
                    self._client_cache[cache_key] = QdrantClient(path=local_path)
                except Exception as e:
                    print(f"[QDRANT WARNING] Local storage '{local_path}' locked ({e}). Falling back to in-memory Qdrant.")
                    mem_key = "memory"
                    if mem_key not in self._client_cache:
                        self._client_cache[mem_key] = QdrantClient(":memory:")
                    return self._client_cache[mem_key]
            return self._client_cache[cache_key]

    def _ensure_collection(self):
        """Creates collection if it does not already exist."""
        if not self.client:
            return
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if self.collection_name not in collections:
                print(f"[QDRANT] Creating collection '{self.collection_name}' with dim {self.embedder.dimension}...")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=self.embedder.dimension, distance=Distance.COSINE)
                )
        except Exception as e:
            print(f"[ERROR] Could not ensure collection '{self.collection_name}': {e}")

    def upsert_documents(self, documents: List[Document]) -> int:
        """Embeds and uploads document chunks into Qdrant."""
        if not documents:
            return 0

        texts = [doc.page_content for doc in documents]
        vectors = self.embedder.encode(texts)
        
        if self.client and QDRANT_INSTALLED:
            points = []
            for idx, (doc, vector) in enumerate(zip(documents, vectors)):
                point_id = idx + 1
                payload = {
                    **doc.metadata,
                    "content": doc.page_content,
                }
                points.append(PointStruct(id=point_id, vector=vector, payload=payload))

            self.client.upsert(collection_name=self.collection_name, points=points)
            print(f"[QDRANT] Successfully indexed {len(points)} chunks into collection '{self.collection_name}'.")
            return len(points)
        else:
            # Resilient in-memory fallback
            self._in_memory_records.clear()
            for idx, (doc, vector) in enumerate(zip(documents, vectors)):
                self._in_memory_records.append({
                    "id": idx + 1,
                    "vector": vector,
                    "payload": {**doc.metadata, "content": doc.page_content}
                })
            print(f"[QDRANT FALLBACK] Indexed {len(self._in_memory_records)} chunks in memory.")
            return len(self._in_memory_records)

    def search_dense(self, query: str, top_k: int = 6) -> List[Tuple[Document, float]]:
        """Dense semantic search using vector cosine similarity."""
        query_vector = self.embedder.encode([query])[0]
        
        if self.client and QDRANT_INSTALLED:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k
            )
            matched_docs = []
            for r in results:
                payload = r.payload or {}
                content = payload.get("content", "")
                meta = {k: v for k, v in payload.items() if k != "content"}
                matched_docs.append((Document(page_content=content, metadata=meta), float(r.score)))
            return matched_docs
        else:
            import math
            scored = []
            q_norm = math.sqrt(sum(x * x for x in query_vector)) or 1.0
            for rec in self._in_memory_records:
                vec = rec["vector"]
                v_norm = math.sqrt(sum(x * x for x in vec)) or 1.0
                dot = sum(a * b for a, b in zip(query_vector, vec))
                sim = dot / (q_norm * v_norm)
                payload = rec["payload"]
                content = payload.get("content", "")
                meta = {k: v for k, v in payload.items() if k != "content"}
                scored.append((Document(page_content=content, metadata=meta), float(sim)))
            scored.sort(key=lambda x: x[1], reverse=True)
            return scored[:top_k]

    def get_all_documents(self) -> List[Document]:
        """Fetch all documents for BM25 keyword index building."""
        if self.client and QDRANT_INSTALLED:
            try:
                points, _ = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=1000,
                    with_payload=True,
                    with_vectors=False
                )
                docs = []
                for p in points:
                    payload = p.payload or {}
                    content = payload.get("content", "")
                    meta = {k: v for k, v in payload.items() if k != "content"}
                    docs.append(Document(page_content=content, metadata=meta))
                return docs
            except Exception as e:
                print(f"[WARNING] Could not scroll all documents: {e}")
                return []
        else:
            docs = []
            for rec in self._in_memory_records:
                payload = rec["payload"]
                content = payload.get("content", "")
                meta = {k: v for k, v in payload.items() if k != "content"}
                docs.append(Document(page_content=content, metadata=meta))
            return docs
