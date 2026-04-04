from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, Dict, List
from uuid import uuid4

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from app.services.embeddings import EmbeddingService
from app.services.retrieval import RetrievalService


class RAGPipeline:
    """Modular RAG pipeline with chunking, vector retrieval, and generation."""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        top_k: int = 4,
        embedding_model: str = "sentence-transformers/all-mpnet-base-v2",
        generation_model: str = "google/flan-t5-base",
        chroma_path: str = "./chroma_data",
        collection_name: str = "documents",
    ) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k

        self.embedding_service = EmbeddingService(model_name=embedding_model)
        self.retrieval_service = RetrievalService(
            persist_directory=chroma_path,
            collection_name=collection_name,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(generation_model)
        self.generator = AutoModelForSeq2SeqLM.from_pretrained(generation_model)

    def load_and_clean_text(self, text: str) -> str:
        cleaned_text = text.replace("\x00", " ")
        cleaned_text = re.sub(r"\s+", " ", cleaned_text)
        return cleaned_text.strip()

    def split_text_into_chunks(
        self,
        text: str,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> List[str]:
        size = chunk_size or self.chunk_size
        overlap = chunk_overlap if chunk_overlap is not None else self.chunk_overlap

        if overlap >= size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")

        words = text.split()
        if not words:
            return []

        chunks: List[str] = []
        step = size - overlap

        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            chunk = " ".join(words[start:end]).strip()
            if chunk:
                chunks.append(chunk)
            if end == len(words):
                break
            start += step

        return chunks

    def index_document(self, text: str, source: str | None = None) -> Dict[str, Any]:
        cleaned_text = self.load_and_clean_text(text)
        chunks = self.split_text_into_chunks(cleaned_text)

        if not chunks:
            raise ValueError("No readable content found in the document")

        embeddings = self.embedding_service.generate_embeddings(chunks)
        document_id = str(uuid4())

        ids = [f"{document_id}-{idx}" for idx in range(len(chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "chunk_index": idx,
                "source": source or "unknown",
            }
            for idx in range(len(chunks))
        ]

        self.retrieval_service.add_documents(
            ids=ids,
            texts=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return {
            "document_id": document_id,
            "chunk_count": len(chunks),
            "source": source or "unknown",
        }

    def retrieve_relevant_chunks(self, query: str, top_k: int | None = None) -> List[Dict[str, Any]]:
        cleaned_query = self.load_and_clean_text(query)
        if not cleaned_query:
            raise ValueError("Query cannot be empty")

        query_embedding = self.embedding_service.generate_embeddings([cleaned_query])[0]
        return self.retrieval_service.query(query_embedding=query_embedding, top_k=top_k or self.top_k)

    def generate_answer(self, query: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
        if not retrieved_chunks:
            return "I could not find relevant context in the uploaded documents."

        context = "\n\n".join(chunk["content"] for chunk in retrieved_chunks)
        prompt = (
            "You are a document question-answering assistant. "
            "Use only the provided context. "
            "If the answer is not in the context, say you do not know.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n"
            "Answer:"
        )

        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)

        with torch.no_grad():
            generated_ids = self.generator.generate(
                **inputs,
                max_new_tokens=256,
                do_sample=False,
                temperature=0.0,
            )

        return self.tokenizer.decode(generated_ids[0], skip_special_tokens=True).strip()

    def answer_query(self, query: str, top_k: int | None = None) -> Dict[str, Any]:
        chunks = self.retrieve_relevant_chunks(query=query, top_k=top_k)
        answer = self.generate_answer(query=query, retrieved_chunks=chunks)

        return {
            "answer": answer,
            "context": chunks,
        }


@lru_cache(maxsize=1)
def get_rag_pipeline() -> RAGPipeline:
    return RAGPipeline()
