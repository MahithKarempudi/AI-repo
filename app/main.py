import os
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import get_system_status
from app import config
from app.services import document_service, vector_service, llm_service

app = FastAPI(
    title="AI-Powered Semantic Search API",
    description="Backend API for document ingestion, vector indexing, semantic search, and RAG insights.",
    version="1.0.0"
)

# Enable CORS for frontend flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class IngestTextRequest(BaseModel):
    text: str
    filename: str
    chunk_size: int = 500
    chunk_overlap: int = 50

class SearchRequest(BaseModel):
    query: str
    k: int = 4
    threshold: float = 0.0

class InsightsRequest(BaseModel):
    query: str
    provider: str = "gemini"
    api_key: str = ""
    k: int = 4
    threshold: float = 0.0

class SettingsRequest(BaseModel):
    gemini_key: Optional[str] = None
    hf_key: Optional[str] = None

# Ensure data directory exists
os.makedirs(config.CHROMA_DB_DIR, exist_ok=True)

# 1. System Status Endpoint
@app.get("/api/status")
async def get_status():
    """Returns the current state of the backend configuration and key settings."""
    return get_system_status()

# 2. Settings Endpoint
@app.post("/api/settings")
async def update_settings(req: SettingsRequest):
    """Updates API keys dynamically in memory."""
    if req.gemini_key is not None:
        config.GEMINI_API_KEY = req.gemini_key.strip()
    if req.hf_key is not None:
        config.HUGGINGFACEHUB_API_TOKEN = req.hf_key.strip()
    return {"message": "Settings updated successfully", "status": get_system_status()}

# 3. Document Ingestion Endpoints
@app.post("/api/ingest-text")
async def ingest_text(req: IngestTextRequest):
    """Ingests plain text directly as a document chunked into vector store."""
    try:
        text_bytes = req.text.encode("utf-8")
        chunks = document_service.process_file(
            file_bytes=text_bytes,
            filename=req.filename,
            chunk_size=req.chunk_size,
            chunk_overlap=req.chunk_overlap
        )
        if not chunks:
            raise HTTPException(status_code=400, detail="Document could not be split into any valid chunks.")
            
        ingested_count = vector_service.ingest_chunks(chunks)
        return {
            "message": "Text ingested successfully",
            "filename": req.filename,
            "chunks_count": ingested_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ingest-file")
async def ingest_file(
    file: UploadFile = File(...),
    chunk_size: int = Form(500),
    chunk_overlap: int = Form(50)
):
    """Handles file uploads (PDF, TXT, MD, etc.), extracts content, and stores vector embeddings."""
    try:
        file_bytes = await file.read()
        chunks = document_service.process_file(
            file_bytes=file_bytes,
            filename=file.filename,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        if not chunks:
            raise HTTPException(status_code=400, detail="File content is empty or unsupported format.")
            
        ingested_count = vector_service.ingest_chunks(chunks)
        return {
            "message": "File ingested successfully",
            "filename": file.filename,
            "chunks_count": ingested_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 4. Document Management Endpoints
@app.get("/api/documents")
async def get_documents():
    """Lists all unique ingested files and their indexing status."""
    try:
        docs = vector_service.list_documents()
        return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/documents/{filename}")
async def delete_document(filename: str):
    """Deletes all chunks and embeddings for a given document."""
    try:
        success = vector_service.delete_document(filename)
        if not success:
            raise HTTPException(status_code=404, detail="Document not found or error occurred.")
        return {"message": f"Document '{filename}' deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 5. Semantic Search Endpoint
@app.post("/api/search")
async def search(req: SearchRequest):
    """Performs similarity search against ChromaDB."""
    try:
        results = vector_service.search_similarity(
            query=req.query,
            k=req.k,
            threshold=req.threshold
        )
        return {"query": req.query, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 6. RAG / Insight Generation Endpoint
@app.post("/api/insights")
async def generate_insights(req: InsightsRequest):
    """Retrieves document chunks using semantic search and feeds them to the LLM to answer the query."""
    try:
        # Step 1: Retrieve context chunks
        chunks = vector_service.search_similarity(
            query=req.query,
            k=req.k,
            threshold=req.threshold
        )
        
        # Step 2: Generate response from LLM
        # Use provided key override if available
        api_key = req.api_key if req.api_key else ""
        answer = llm_service.generate_insights(
            query=req.query,
            chunks=chunks,
            provider=req.provider,
            api_key_override=api_key
        )
        
        return {
            "query": req.query,
            "answer": answer,
            "context_chunks": chunks
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve SPA Frontend
# Route for the root URL
@app.get("/")
async def read_root():
    """Serves the Single Page Application HTML."""
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Welcome to AI-Powered Semantic Search! Frontend files are missing."}

# Handle favicon and legacy media requests to prevent 404 logs
@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

@app.get("/static/media/Inter-Regular.woff2", include_in_schema=False)
async def inter_font_fallback():
    return Response(status_code=204)

# Mount static files (CSS, JS)
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
