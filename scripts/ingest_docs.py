"""CLI and Automated Ingestion Pipeline for HR Policy Documents."""
import os
import sys
import time
from pathlib import Path

# Force UTF-8 for Windows PowerShell output
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.ingestion.document_loader import MultiFormatDocumentLoader
from src.ingestion.chunker import PolicyChunker
from src.ingestion.vector_store import QdrantVectorStoreManager
from scripts.generate_sample_docs import generate_sample_documents


def run_ingestion_pipeline(docs_dir: str = "./data/sample_policies", vector_mgr: QdrantVectorStoreManager = None):
    print("=================================================================")
    print("        🚀 HR POLICY ASSISTANT - DATA INGESTION PIPELINE         ")
    print("=================================================================")
    start_time = time.time()

    target_dir = Path(docs_dir)
    if not target_dir.exists() or not any(target_dir.iterdir()):
        print(f"[INFO] '{docs_dir}' is empty or does not exist. Generating sample documents...")
        generate_sample_documents(docs_dir)

    # 1. Multi-Format Loading
    print(f"\n[PHASE 1] Scanning and parsing documents from: {docs_dir}")
    loader = MultiFormatDocumentLoader()
    raw_docs = loader.load_directory(docs_dir)
    print(f"Loaded {len(raw_docs)} document sections across PDF, DOCX, and PPTX.")

    if not raw_docs:
        print("[ERROR] No valid document content found. Exiting ingestion.")
        return 0

    # 2. Semantic & Hierarchical Chunking
    print("\n[PHASE 2] Applying recursive chunking with policy metadata enrichment...")
    chunker = PolicyChunker()
    chunks = chunker.chunk_documents(raw_docs)
    print(f"Generated {len(chunks)} enriched policy chunks.")

    # 3. Vector Storage & Dense Embeddings
    print("\n[PHASE 3] Generating embeddings and upserting into Qdrant...")
    vector_mgr = vector_mgr or QdrantVectorStoreManager()
    indexed_count = vector_mgr.upsert_documents(chunks)

    elapsed = round(time.time() - start_time, 2)
    print(f"\n✅ [SUCCESS] Ingestion completed in {elapsed}s.")
    print(f"   - Total Documents Parsed: {len(raw_docs)}")
    print(f"   - Total Vector Chunks Stored: {indexed_count}")
    print(f"   - Qdrant Collection: '{vector_mgr.collection_name}'")
    print("=================================================================\n")
    return indexed_count


if __name__ == "__main__":
    docs_path = sys.argv[1] if len(sys.argv) > 1 else "./data/sample_policies"
    run_ingestion_pipeline(docs_path)
