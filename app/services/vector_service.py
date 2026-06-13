import os
from typing import List, Dict, Any, Tuple
import chromadb
from chromadb.config import Settings

# Try importing from modern LangChain paths
try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceEmbeddings

from langchain_community.vectorstores import Chroma
try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document

from app.config import CHROMA_DB_DIR, EMBEDDING_MODEL_NAME

# Global client and embedding references
_chroma_client = None
_embeddings = None
_vector_store = None
COLLECTION_NAME = "semantic_search_docs"

def get_chroma_client() -> chromadb.PersistentClient:
    """Returns the persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        os.makedirs(CHROMA_DB_DIR, exist_ok=True)
        # Initialize native Chroma persistent client
        _chroma_client = chromadb.PersistentClient(
            path=CHROMA_DB_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
    return _chroma_client

def get_embeddings() -> HuggingFaceEmbeddings:
    """Initializes and returns the local HuggingFaceEmbeddings model."""
    global _embeddings
    if _embeddings is None:
        # Load local embedding model
        # Device is automatically configured to use GPU (cuda), MPS (Apple Silicon), or CPU
        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            encode_kwargs={"normalize_embeddings": True}
        )
    return _embeddings

def get_vector_store() -> Chroma:
    """Returns the LangChain Chroma vector store wrapper."""
    global _vector_store
    if _vector_store is None:
        client = get_chroma_client()
        embeddings = get_embeddings()
        _vector_store = Chroma(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings
        )
    return _vector_store

def ingest_chunks(chunks: List[Dict[str, Any]]) -> int:
    """
    Ingests a list of formatted chunk dicts into ChromaDB.
    Returns the number of successfully ingested chunks.
    """
    if not chunks:
        return 0
        
    vector_store = get_vector_store()
    
    # Convert dicts back to LangChain Documents
    documents = [
        Document(
            page_content=chunk["text"],
            metadata=chunk["metadata"]
        )
        for chunk in chunks
    ]
    
    # Ingest using vector store
    vector_store.add_documents(documents)
    return len(documents)

def search_similarity(
    query: str, 
    k: int = 4, 
    threshold: float = 0.0
) -> List[Dict[str, Any]]:
    """
    Performs a semantic similarity search in ChromaDB.
    Returns matching chunks with metadata and cosine similarity scores.
    """
    vector_store = get_vector_store()
    
    # similarity_search_with_relevance_scores returns (Document, score)
    # Chroma returns cosine similarity mapped to [0, 1] (or distance-based scores)
    try:
        results = vector_store.similarity_search_with_relevance_scores(query, k=k)
    except Exception:
        # Fallback to standard similarity search if relevance scores fail
        results_docs = vector_store.similarity_search(query, k=k)
        results = [(doc, 1.0) for doc in results_docs] # Give dummy score
        
    formatted_results = []
    for doc, score in results:
        # Filter by threshold if specified
        if score >= threshold:
            formatted_results.append({
                "text": doc.page_content,
                "metadata": doc.metadata,
                "score": float(score)
            })
            
    return formatted_results

def list_documents() -> List[Dict[str, Any]]:
    """
    Retrieves all documents stored in ChromaDB and aggregates stats.
    Returns a list of dicts: {'filename': str, 'chunk_count': int, 'pages': int}
    """
    client = get_chroma_client()
    try:
        collection = client.get_collection(name=COLLECTION_NAME)
    except ValueError:
        # Collection does not exist yet
        return []
        
    # Get all entries (we only need the metadatas)
    data = collection.get(include=["metadatas"])
    metadatas = data.get("metadatas", [])
    
    if not metadatas:
        return []
        
    # Aggregate stats by source filename
    doc_stats = {}
    for meta in metadatas:
        if not meta or "source" not in meta:
            continue
        source = meta["source"]
        page = meta.get("page", 1)
        
        if source not in doc_stats:
            doc_stats[source] = {
                "filename": source,
                "chunk_count": 0,
                "pages": set()
            }
        
        doc_stats[source]["chunk_count"] += 1
        doc_stats[source]["pages"].add(page)
        
    # Format and convert page sets to counts
    results = []
    for source, stats in doc_stats.items():
        results.append({
            "filename": stats["filename"],
            "chunk_count": stats["chunk_count"],
            "pages_count": len(stats["pages"])
        })
        
    return results

def delete_document(filename: str) -> bool:
    """
    Deletes all vector embeddings associated with the specified filename.
    Returns True if deletion succeeded, False otherwise.
    """
    client = get_chroma_client()
    try:
        collection = client.get_collection(name=COLLECTION_NAME)
        # Delete using the metadata source filter
        collection.delete(where={"source": filename})
        return True
    except Exception as e:
        print(f"Error deleting document {filename}: {str(e)}")
        return False
