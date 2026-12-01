"""Semantic and Recursive Text Chunking with Policy Metadata Preservation."""
from typing import List
import hashlib
from src.ingestion.document_loader import Document
from config.settings import settings


class PolicyChunker:
    """Chunks documents while preserving policy hierarchy, section headings, and page context."""

    def __init__(self, chunk_size: int = settings.CHUNK_SIZE, chunk_overlap: int = settings.CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _split_text(self, text: str) -> List[str]:
        """Recursive splitting by paragraph, newline, sentence, and space."""
        separators = ["\n\n", "\n", ". ", "; ", " ", ""]
        chunks = []
        
        def recursive_split(subtext: str, sep_idx: int):
            if len(subtext) <= self.chunk_size:
                if subtext.strip():
                    chunks.append(subtext.strip())
                return
            
            if sep_idx >= len(separators):
                # Hard truncate if no separators left
                for i in range(0, len(subtext), self.chunk_size - self.chunk_overlap):
                    chunk = subtext[i : i + self.chunk_size].strip()
                    if chunk:
                        chunks.append(chunk)
                return
                
            separator = separators[sep_idx]
            parts = subtext.split(separator) if separator else list(subtext)
            
            current_chunk = []
            current_len = 0
            
            for part in parts:
                part_len = len(part) + len(separator)
                if current_len + part_len > self.chunk_size and current_chunk:
                    joined = separator.join(current_chunk).strip()
                    if joined:
                        chunks.append(joined)
                    
                    # Compute overlap from previous tokens
                    overlap_tokens = []
                    overlap_len = 0
                    for token in reversed(current_chunk):
                        if overlap_len + len(token) <= self.chunk_overlap:
                            overlap_tokens.insert(0, token)
                            overlap_len += len(token) + len(separator)
                        else:
                            break
                    current_chunk = overlap_tokens
                    current_len = overlap_len
                    
                current_chunk.append(part)
                current_len += part_len
                
            if current_chunk:
                joined = separator.join(current_chunk).strip()
                if joined:
                    chunks.append(joined)

        recursive_split(text, 0)
        return chunks

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Split a list of documents into standardized chunks with enriched metadata."""
        chunked_docs = []
        
        for doc in documents:
            raw_text = doc.page_content.strip()
            if not raw_text:
                continue
                
            raw_chunks = self._split_text(raw_text)
            source_file = doc.metadata.get("source", "unknown")
            page_no = doc.metadata.get("page", 1)
            section = doc.metadata.get("section", "General")
            
            for idx, chunk_text in enumerate(raw_chunks):
                chunk_id = hashlib.md5(f"{source_file}_{page_no}_{idx}_{chunk_text[:50]}".encode()).hexdigest()[:12]
                
                # Contextual header prepended to chunk for dense semantic alignment
                contextual_content = f"[{source_file} | Section: {section} | Page: {page_no}]\n{chunk_text}"
                
                enriched_metadata = {
                    **doc.metadata,
                    "chunk_id": chunk_id,
                    "chunk_index": idx,
                    "raw_chunk": chunk_text,
                    "citation": f"{source_file} (Page {page_no}, Section '{section}')"
                }
                
                chunked_docs.append(Document(page_content=contextual_content, metadata=enriched_metadata))
                
        return chunked_docs

