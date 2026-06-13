import os
import re
from typing import List, Dict, Any
import requests

from app.config import GEMINI_API_KEY, HUGGINGFACEHUB_API_TOKEN

def generate_insights_with_gemini(prompt: str, api_key: str) -> str:
    """Generates insights using Google Gemini API."""
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        # Using gemini-1.5-flash as the primary fast and capable model
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error generating insights with Gemini API: {str(e)}"

def generate_insights_with_hf(prompt: str, api_key: str, model_id: str = "meta-llama/Meta-Llama-3-8B-Instruct") -> str:
    """Generates insights using Hugging Face Inference API."""
    try:
        # We make a direct API call to HF Inference API to stay lightweight
        headers = {"Authorization": f"Bearer {api_key}"}
        api_url = f"https://api-inference.huggingface.co/models/{model_id}"
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 800,
                "temperature": 0.3,
                "return_full_text": False
            }
        }
        
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, list) and len(result) > 0:
                return result[0].get("generated_text", "No text generated.")
            elif isinstance(result, dict):
                return result.get("generated_text", "No text generated.")
            return str(result)
        else:
            return f"Hugging Face API returned error status {response.status_code}: {response.text}"
    except Exception as e:
        return f"Error generating insights with Hugging Face API: {str(e)}"

def generate_offline_fallback(query: str, chunks: List[Dict[str, Any]]) -> str:
    """
    Generates a smart extractive summary/insight offline based on keyword matching.
    Provides a premium fallback experience when no LLM API keys are provided.
    """
    # Clean the query into search keywords
    keywords = [w.lower() for w in re.split(r'\W+', query) if len(w) > 3]
    
    sentences_extracted = []
    
    for idx, chunk in enumerate(chunks):
        text = chunk["text"]
        source = chunk["metadata"].get("source", "Unknown")
        page = chunk["metadata"].get("page", 1)
        
        # Split text into sentences
        sentences = re.split(r'(?<=[.!?]) +', text)
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # Score sentence based on keyword matching
            score = sum(1 for kw in keywords if kw in sentence.lower())
            if score > 0 or len(keywords) == 0:
                # Add source suffix
                sentences_extracted.append((sentence, score, source, page))
                
    # Sort sentences by keyword match score
    sentences_extracted.sort(key=lambda x: x[1], reverse=True)
    
    # Take top sentences and group them
    selected_sentences = []
    seen = set()
    for sentence, score, source, page in sentences_extracted[:8]: # Top 8 sentences
        if sentence.lower() not in seen:
            seen.add(sentence.lower())
            selected_sentences.append(f"- **{sentence}** *(Source: {source}, Page {page})*")
            
    summary_text = "\n".join(selected_sentences) if selected_sentences else "No directly matching statements found in the document chunks."
    
    offline_msg = (
        "> [!NOTE]\n"
        "> Running in **Offline Sandbox Mode** because no API keys were configured. "
        "To activate advanced generative reasoning and natural language answers, "
        "please configure a **Google Gemini API Key** or **Hugging Face Token** in the Settings tab.\n\n"
        "### Extracted Contextual Statements:\n"
        f"Based on your query *\"{query}\"*, here are the most relevant statements extracted directly from the ingested documents:\n\n"
        f"{summary_text}"
    )
    return offline_msg

def generate_insights(
    query: str, 
    chunks: List[Dict[str, Any]], 
    provider: str = "gemini",
    api_key_override: str = ""
) -> str:
    """
    Combines chunks into a context prompt and queries the selected LLM provider.
    """
    if not chunks:
        return "No context chunks provided. Please ingest some documents first."
        
    # Check key resolution (use override if provided, else config)
    gemini_key = api_key_override if provider == "gemini" and api_key_override else GEMINI_API_KEY
    hf_key = api_key_override if provider == "huggingface" and api_key_override else HUGGINGFACEHUB_API_TOKEN
    
    # If no keys are available for the requested provider, fall back to offline or other configured key
    if provider == "gemini" and not gemini_key:
        if hf_key:
            provider = "huggingface"
        else:
            return generate_offline_fallback(query, chunks)
            
    if provider == "huggingface" and not hf_key:
        if gemini_key:
            provider = "gemini"
        else:
            return generate_offline_fallback(query, chunks)
            
    # Construct prompt
    context_str = ""
    for idx, chunk in enumerate(chunks, 1):
        source = chunk["metadata"].get("source", "Unknown")
        page = chunk["metadata"].get("page", 1)
        context_str += f"Context Chunk {idx} (Source: {source}, Page {page}):\n{chunk['text']}\n---\n"
        
    prompt = (
        "You are a sophisticated document intelligence assistant. Your task is to analyze the user's question "
        "and answer it using only the provided context chunks extracted from unstructured documents. "
        "Be extremely objective, truthful, and concise. "
        "If the answer cannot be determined from the context, explain that the context is insufficient but provide "
        "the closest matches from the text.\n\n"
        f"Retrieved Document Context:\n{context_str}\n"
        f"User's Question: {query}\n\n"
        "Provide your answer in clean, beautiful Markdown formatting with headings and bullet points where appropriate."
    )
    
    if provider == "gemini":
        return generate_insights_with_gemini(prompt, gemini_key)
    elif provider == "huggingface":
        return generate_insights_with_hf(prompt, hf_key)
    else:
        return generate_offline_fallback(query, chunks)
