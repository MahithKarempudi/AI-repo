import os
import io
from typing import List, Dict, Any
from pypdf import PdfReader

# Try importing from modern LangChain paths, fall back to legacy if needed
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter

try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document

def parse_text_file(file_content: str, filename: str) -> List[Document]:
    """Parses a text or markdown file and returns a list of LangChain Document objects (one doc)."""
    return [
        Document(
            page_content=file_content,
            metadata={"source": filename, "page": 1}
        )
    ]

def parse_pdf_file(file_bytes: bytes, filename: str) -> List[Document]:
    """Parses a PDF file from bytes, extracting text page-by-page, returning one Document per page."""
    documents = []
    try:
        pdf_reader = PdfReader(io.BytesIO(file_bytes))
        for page_num, page in enumerate(pdf_reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                documents.append(
                    Document(
                        page_content=text,
                        metadata={"source": filename, "page": page_num}
                    )
                )
    except Exception as e:
        raise ValueError(f"Error parsing PDF file {filename}: {str(e)}")
    return documents

def split_documents(documents: List[Document], chunk_size: int = 500, chunk_overlap: int = 50) -> List[Document]:
    """Splits a list of Documents into chunks using RecursiveCharacterTextSplitter."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        add_start_index=True,  # Tracks character start index of chunk in original document
    )
    chunks = text_splitter.split_documents(documents)
    
    # Enrich metadata with a unique chunk identifier
    for idx, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = idx
        
    return chunks

def process_file(file_bytes: bytes, filename: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[Dict[str, Any]]:
    """
    Main service function to parse, chunk, and format document information.
    Returns a list of dicts with 'text' and 'metadata' ready for indexing.
    """
    ext = os.path.splitext(filename)[1].lower()
    
    if ext == ".pdf":
        documents = parse_pdf_file(file_bytes, filename)
    elif ext in [".txt", ".md", ".py", ".json", ".js", ".css", ".html"]:
        try:
            file_content = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            file_content = file_bytes.decode("latin-1")
        documents = parse_text_file(file_content, filename)
    else:
        raise ValueError(f"Unsupported file format: {ext}")
        
    if not documents:
        return []
        
    chunks = split_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    
    # Return formatted results
    return [
        {
            "text": chunk.page_content,
            "metadata": chunk.metadata
        }
        for chunk in chunks
    ]
