from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import chromadb


class RetrievalService:
    """ChromaDB integration for document chunk storage and retrieval."""

    def __init__(
        self,
        persist_directory: str = "./chroma_data",
        collection_name: str = "documents",
    ) -> None:
        db_path = Path(persist_directory)
        db_path.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=str(db_path))
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add_documents(
        self,
        ids: List[str],
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        if not texts:
            return

        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query(self, query_embedding: List[float], top_k: int = 4) -> List[Dict[str, Any]]:
        if self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        output: List[Dict[str, Any]] = []
        for document, metadata, distance in zip(documents, metadatas, distances):
            output.append(
                {
                    "content": document,
                    "metadata": metadata or {},
                    "distance": distance,
                }
            )

        return output
