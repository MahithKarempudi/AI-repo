# Aura Search ✦

A premium **AI-Powered Semantic Search and Document Intelligence System** built using FastAPI, ChromaDB, LangChain, Hugging Face, and Docker. 

Aura Search enables developers to ingest unstructured text and PDF documents, chunk and index them into a high-performance vector database using local sentence embeddings, perform semantic similarity searches, and generate context-augmented insights using Google Gemini or Hugging Face LLMs.

---

## ✦ System Architecture

```mermaid
graph TD
    subgraph Client [Web Interface - Single Page App]
        UI[Dashboard UI]
        Upload[Drag & Drop Uploader]
        Query[Search & Prompt Input]
    end

    subgraph Backend [FastAPI Application]
        API[FastAPI Endpoints]
        DocService[Document Parser & Chunking]
        VectorService[Vector Engine Connector]
        LLMService[LLM Prompt Orchestrator]
    end

    subgraph Database [Storage & Vector Index]
        Chroma[Chroma DB]
        HFEmbed[Local Sentence Embeddings<br>all-MiniLM-L6-v2]
    end

    subgraph External [External LLM Services]
        Gemini[Google Gemini API]
        HFHub[Hugging Face Inference Hub]
    end

    UI -->|Ingest File / Text| API
    UI -->|Query Search / Insights| API
    
    API --> DocService
    DocService -->|Text / PDF Parsing| VectorService
    VectorService -->|Embed Chunks| HFEmbed
    HFEmbed -->|Store Vectors| Chroma
    
    API -->|Similarity Search| VectorService
    VectorService -->|Query Matches| Chroma
    
    API -->|Synthesize RAG| LLMService
    LLMService -->|Embed Query| VectorService
    LLMService -->|Send Context + Prompt| Gemini
    LLMService -->|Send Context + Prompt| HFHub
```

---

## ✦ Features

- **Semantic Retrieval**: Context-aware similarity search mapping questions directly to relevant concepts in documents (not just keyword matching) using cosine similarity.
- **RAG Insight Generator (Retrieval-Augmented Generation)**: Synthesizes structured markdown summaries and answers to user queries using retrieved document contexts as ground truth.
- **Local Vectors & Embedding Engine**: Uses the lightweight `all-MiniLM-L6-v2` model locally (runs entirely on CPU/Apple Silicon), meaning zero API costs or keys required for vector storage.
- **Multi-Model Support**: Integrated with Google Gemini API (`gemini-1.5-flash`) and Hugging Face Hub.
- **Offline Sandbox Fallback**: Works completely offline out-of-the-box using a heuristic extractive summarization fallback if no external API keys are configured.
- **Drag-and-Drop Ingestion**: Supports uploading PDFs, text, markdown, or direct raw text copy-paste.
- **Premium Glassmorphism Dashboard**: Fully responsive dark mode dashboard with dynamic slide-in animations, visual match scores, upload indicators, and key status badges.
- **Containerized Deployment**: Ready-to-go `Dockerfile` with embedding pre-download and docker-compose configurations.

---

## ✦ Getting Started

### Prerequisites
- Python 3.11 or later
- Docker (optional, for containerized execution)

---

### Method 1: Local Development (Recommended)

1. **Clone or navigate to the workspace** and create a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Verify the backend** using the programmatic test script:
   ```bash
   python verify_backend.py
   ```

4. **Launch the FastAPI Server**:
   ```bash
   python -m uvicorn app.main:app --reload
   ```

5. **Open the web app**:
   Access the UI by opening [http://localhost:8000](http://localhost:8000) in your browser.

---

### Method 2: Docker Container Execution

Aura Search is pre-configured to download the Hugging Face sentence embedding model during build time so the container boots up instantly without dynamic runtime model downloads.

1. **Build and start the container**:
   ```bash
   docker-compose up -d --build
   ```

2. **Access the application**:
   Open [http://localhost:8000](http://localhost:8000).

3. **Stop the container**:
   ```bash
   docker-compose down
   ```

---

## ✦ Environment Settings & Keys

To load keys automatically on startup, copy `.env.example` to `.env` and fill in your values:

```env
# API Keys (Provide at least one for advanced LLM generation)
GEMINI_API_KEY="AIzaSyYourGeminiKeyHere"
HUGGINGFACEHUB_API_TOKEN="hf_YourHFTokenHere"

# Custom directories
CHROMA_DB_DIR="./data/chroma"
```

> [!TIP]
> You don't have to restart the server to supply keys. You can also configure API keys dynamically directly from the **Core Config** tab in the Web UI, which securely stores them in the active session memory.

---

## ✦ REST API Documentation

| Endpoint | Method | Payload | Description |
| :--- | :---: | :--- | :--- |
| `/api/status` | `GET` | *None* | Returns active embedding model and API keys configuration status. |
| `/api/settings` | `POST` | `{"gemini_key": "...", "hf_key": "..."}` | Updates the API keys in session memory dynamically. |
| `/api/ingest-file` | `POST` | Multipart: `file`, `chunk_size`, `chunk_overlap` | Extracts text from PDF/TXT, chunks it, and indexes it in Chroma. |
| `/api/ingest-text` | `POST` | `{"text": "...", "filename": "...", "chunk_size": 500}` | Indexes raw text string directly as a document. |
| `/api/documents` | `GET` | *None* | Lists all unique ingested filenames, chunk counts, and page lengths. |
| `/api/documents/{filename}` | `DELETE` | Path parameter | Removes all embeddings and records for a document. |
| `/api/search` | `POST` | `{"query": "...", "k": 4, "threshold": 0.0}` | Runs similarity search and returns matching text segments. |
| `/api/insights` | `POST` | `{"query": "...", "provider": "gemini", "k": 4}` | Performs RAG, feeding top matching contexts to selected LLM. |
