"""Document loading module supporting PDF, DOCX, and PPTX formats."""
import os
from typing import List, Dict, Any
from pathlib import Path


class Document:
    """Standardized document representation."""
    def __init__(self, page_content: str, metadata: Dict[str, Any]):
        self.page_content = page_content
        self.metadata = metadata

    def __repr__(self):
        return f"Document(source='{self.metadata.get('source', '')}', page/slide={self.metadata.get('page', 1)}, len={len(self.page_content)})"


class MultiFormatDocumentLoader:
    """Loads HR policy documents across PDF, DOCX, and PPTX formats with rich metadata."""

    @staticmethod
    def load_pdf(file_path: str) -> List[Document]:
        """Extract text page-by-page from PDF."""
        documents = []
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            doc_name = Path(file_path).name
            for page_idx, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    documents.append(
                        Document(
                            page_content=text.strip(),
                            metadata={
                                "source": doc_name,
                                "file_path": file_path,
                                "file_type": "pdf",
                                "page": page_idx + 1,
                                "total_pages": len(reader.pages),
                            }
                        )
                    )
        except Exception as e:
            print(f"[ERROR] Failed loading PDF '{file_path}': {e}")
        return documents

    @staticmethod
    def load_docx(file_path: str) -> List[Document]:
        """Extract text and headers section-by-section from DOCX."""
        documents = []
        try:
            import docx
            doc = docx.Document(file_path)
            doc_name = Path(file_path).name
            
            current_section = "General"
            buffer = []
            section_page = 1
            
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                # Heading detection
                if para.style.name.startswith("Heading"):
                    if buffer:
                        documents.append(
                            Document(
                                page_content="\n".join(buffer),
                                metadata={
                                    "source": doc_name,
                                    "file_path": file_path,
                                    "file_type": "docx",
                                    "section": current_section,
                                    "page": section_page,
                                }
                            )
                        )
                        buffer = []
                        section_page += 1
                    current_section = text
                buffer.append(text)
                
            if buffer:
                documents.append(
                    Document(
                        page_content="\n".join(buffer),
                        metadata={
                            "source": doc_name,
                            "file_path": file_path,
                            "file_type": "docx",
                            "section": current_section,
                            "page": section_page,
                        }
                    )
                )
        except Exception as e:
            print(f"[ERROR] Failed loading DOCX '{file_path}': {e}")
        return documents

    @staticmethod
    def load_pptx(file_path: str) -> List[Document]:
        """Extract text slide-by-slide from PPTX presentations."""
        documents = []
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            doc_name = Path(file_path).name
            
            for slide_idx, slide in enumerate(prs.slides):
                slide_texts = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_texts.append(shape.text.strip())
                
                content = "\n".join(slide_texts).strip()
                if content:
                    documents.append(
                        Document(
                            page_content=content,
                            metadata={
                                "source": doc_name,
                                "file_path": file_path,
                                "file_type": "pptx",
                                "page": slide_idx + 1,
                                "total_slides": len(prs.slides),
                            }
                        )
                    )
        except Exception as e:
            print(f"[ERROR] Failed loading PPTX '{file_path}': {e}")
        return documents

    @classmethod
    def load_file(cls, file_path: str) -> List[Document]:
        """Load single file dispatching by extension."""
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            return cls.load_pdf(file_path)
        elif ext == ".docx":
            return cls.load_docx(file_path)
        elif ext in [".pptx", ".ppt"]:
            return cls.load_pptx(file_path)
        elif ext in [".txt", ".md"]:
            doc_name = Path(file_path).name
            with open(file_path, "r", encoding="utf-8") as f:
                return [Document(
                    page_content=f.read(),
                    metadata={"source": doc_name, "file_path": file_path, "file_type": ext[1:], "page": 1}
                )]
        else:
            print(f"[WARNING] Unsupported file format: {ext}")
            return []

    @classmethod
    def load_directory(cls, dir_path: str) -> List[Document]:
        """Recursively scan a directory and load all supported documents."""
        all_docs = []
        target_dir = Path(dir_path)
        if not target_dir.exists():
            return []
            
        for file_path in target_dir.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in [".pdf", ".docx", ".pptx", ".txt", ".md"]:
                docs = cls.load_file(str(file_path))
                all_docs.extend(docs)
                print(f"[INGESTION] Loaded {len(docs)} segments from {file_path.name}")
        return all_docs

