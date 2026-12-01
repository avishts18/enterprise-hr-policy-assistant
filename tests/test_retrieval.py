"""Unit tests for Document Loading, Chunking, and Hybrid Retrieval."""
import unittest
from src.ingestion.document_loader import Document
from src.ingestion.chunker import PolicyChunker
from src.retrieval.reranker import CrossEncoderReranker


class TestRetrieval(unittest.TestCase):
    def test_chunker_splits_and_enriches(self):
        chunker = PolicyChunker(chunk_size=100, chunk_overlap=20)
        docs = [
            Document(
                page_content="Policy 123. This is a very long policy section describing company benefits and employee entitlements in full detail across multiple paragraphs.",
                metadata={"source": "HR-TEST.docx", "page": 1, "section": "Leave"}
            )
        ]
        chunks = chunker.chunk_documents(docs)
        self.assertTrue(len(chunks) > 0)
        self.assertIn("chunk_id", chunks[0].metadata)
        self.assertIn("citation", chunks[0].metadata)
        self.assertIn("HR-TEST.docx", chunks[0].page_content)

    def test_reranker_prioritizes_relevant_content(self):
        reranker = CrossEncoderReranker()
        query = "paternal leave benefits"
        doc1 = Document("Employees receive 16 weeks of paid parental leave.", {"source": "doc1"})
        doc2 = Document("The office cafeteria provides lunch at 12 PM.", {"source": "doc2"})
        
        results = reranker.rerank(query, [doc2, doc1], top_k=2)
        self.assertEqual(len(results), 2)
        # doc1 should be ranked first due to term overlap and relevance
        self.assertEqual(results[0][0].metadata["source"], "doc1")


if __name__ == "__main__":
    unittest.main()
