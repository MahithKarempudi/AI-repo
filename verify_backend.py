#!/usr/bin/env python3
"""
Verification script for Aura Search.
Tests chunking, vector indexing in ChromaDB, semantic similarity search, and offline summary generation.
"""
import os
import sys

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services import document_service, vector_service, llm_service

def run_verification():
    print("=" * 60)
    print("AURA SEARCH SYSTEM VERIFICATION")
    print("=" * 60)
    
    # 1. Mock Document Content
    mock_filename = "quantum_computing_primer.txt"
    mock_content = """
Quantum computing is a rapidly-emerging technology that harnesses the laws of quantum mechanics to solve problems too complex for classical computers. 
Today, IBM Quantum makes real quantum hardware—a tool scientists only began to imagine three decades ago—available to hundreds of thousands of developers.
At the heart of a quantum computer is the qubit, which can represent a 0, a 1, or any proportion of both in a phenomenon called superposition.
Entanglement is another quantum mechanic effect. It describes a connection between qubits where the state of one qubit gives immediate information about the other.
Decoherence is the loss of quantum behavior, caused by environmental noise (like heat or electromagnetic radiation) disrupting the qubits.
Scientists use quantum algorithms, like Shor's algorithm for factoring large numbers or Grover's algorithm for searching unsorted databases, to achieve quantum speedup.
    """.strip()
    
    print(f"\n[Step 1] Ingesting mock document: {mock_filename}")
    print(f"Document length: {len(mock_content)} characters.")
    
    # Convert content to bytes to simulate file upload
    file_bytes = mock_content.encode("utf-8")
    
    # 2. Chunking
    print("\n[Step 2] Processing and chunking document...")
    chunks = document_service.process_file(
        file_bytes=file_bytes,
        filename=mock_filename,
        chunk_size=250,      # smaller chunk size to test chunking
        chunk_overlap=30
    )
    
    print(f"Generated {len(chunks)} chunks.")
    for idx, chunk in enumerate(chunks):
        print(f"  Chunk {idx + 1}:")
        print(f"    Metadata: {chunk['metadata']}")
        print(f"    Preview: {chunk['text'][:90]}...")
        
    if not chunks:
        print("FAIL: No chunks were generated!")
        sys.exit(1)
        
    # 3. Embedding and Indexing
    print("\n[Step 3] Initializing local Hugging Face Embeddings and indexing in ChromaDB...")
    try:
        # Load embedding model and database client to verify initialization
        embeddings = vector_service.get_embeddings()
        print("  - Embeddings model 'all-MiniLM-L6-v2' successfully loaded.")
        
        vector_store = vector_service.get_vector_store()
        print("  - Chroma Vector Store successfully initialized.")
        
        # Clean any existing embeddings for this mock file
        vector_service.delete_document(mock_filename)
        
        # Ingest
        ingested_count = vector_service.ingest_chunks(chunks)
        print(f"  - Successfully indexed {ingested_count} chunks in ChromaDB.")
        
    except Exception as e:
        print(f"FAIL: Error during indexing: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
    # 4. Semantic Similarity Search
    query = "What is a qubit and superposition?"
    print(f"\n[Step 4] Running Semantic Search for: '{query}'")
    try:
        search_results = vector_service.search_similarity(query, k=2, threshold=0.1)
        print(f"Retrieved {len(search_results)} relevant matches:")
        
        for idx, result in enumerate(search_results):
            print(f"  Match {idx + 1} (Score: {result['score']:.4f}):")
            print(f"    Source: {result['metadata'].get('source')} (Page {result['metadata'].get('page')})")
            print(f"    Text: {result['text']}")
            
        if not search_results:
            print("WARNING: No search results returned. Check if the threshold is too high.")
            
    except Exception as e:
        print(f"FAIL: Error during semantic search: {str(e)}")
        sys.exit(1)
        
    # 5. Offline Insight Generation
    print(f"\n[Step 5] Testing Offline/Mock Insight Generator fallback...")
    try:
        offline_insight = llm_service.generate_insights(
            query=query,
            chunks=search_results,
            provider="offline"
        )
        print("\nGenerated Output:")
        print("-" * 50)
        print(offline_insight)
        print("-" * 50)
        
        if "Offline Sandbox Mode" not in offline_insight:
            print("FAIL: Extractive summary formatting did not work as expected.")
            sys.exit(1)
            
    except Exception as e:
        print(f"FAIL: Error during offline generation: {str(e)}")
        sys.exit(1)
        
    # Clean up the test database document
    vector_service.delete_document(mock_filename)
    print("\n[Step 6] Test database cleanup completed successfully.")
    
    print("\n" + "=" * 60)
    print("VERIFICATION COMPLETED SUCCESSFULLY - SYSTEM READY")
    print("=" * 60)

if __name__ == "__main__":
    run_verification()
