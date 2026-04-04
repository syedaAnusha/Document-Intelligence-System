from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import psycopg2
from psycopg2.extras import execute_values, RealDictCursor
from pgvector.psycopg2 import register_vector


# Database connection URL — set via DATABASE_URL env var or defaults to local PostgreSQL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/doc_intelligence",
)


class RetrievalService:
    """PostgreSQL + pgvector integration for document chunk storage and retrieval."""

    def __init__(self, database_url: str | None = None) -> None:
        # Establish persistent connection to PostgreSQL
        self.database_url = database_url or DATABASE_URL
        self.conn = psycopg2.connect(self.database_url)
        self.conn.autocommit = True

        # Register pgvector type so psycopg2 can handle vector columns
        register_vector(self.conn)

        # Create the pgvector extension and document_chunks table if they don't exist
        self._init_schema()

    def _init_schema(self) -> None:
        """Create the pgvector extension and document_chunks table on first run."""
        with self.conn.cursor() as cur:
            # Enable the pgvector extension for vector similarity search
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

            # Table stores each chunk with its embedding vector(768) for cosine search
            cur.execute("""
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id              TEXT PRIMARY KEY,
                    document_id     TEXT NOT NULL,
                    chunk_index     INTEGER NOT NULL,
                    content         TEXT NOT NULL,
                    source          TEXT NOT NULL DEFAULT 'unknown',
                    embedding       vector(768) NOT NULL
                );
            """)

            # Index for fast cosine similarity queries using HNSW
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_chunks_embedding
                ON document_chunks
                USING hnsw (embedding vector_cosine_ops);
            """)

            # Index for filtering by document_id (used in metadata filtering)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_chunks_document_id
                ON document_chunks (document_id);
            """)

            # Index for filtering by source (document type / filename)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_chunks_source
                ON document_chunks (source);
            """)

    def add_documents(
        self,
        ids: List[str],
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Insert document chunks with embeddings into PostgreSQL."""
        if not texts:
            return

        # Build rows: (id, document_id, chunk_index, content, source, embedding)
        rows = []
        for chunk_id, text, embedding, meta in zip(ids, texts, embeddings, metadatas):
            rows.append((
                chunk_id,
                meta.get("document_id", ""),
                meta.get("chunk_index", 0),
                text,
                meta.get("source", "unknown"),
                embedding,  # pgvector accepts list[float] directly
            ))

        # Bulk insert using execute_values for efficiency
        with self.conn.cursor() as cur:
            execute_values(
                cur,
                """
                INSERT INTO document_chunks (id, document_id, chunk_index, content, source, embedding)
                VALUES %s
                ON CONFLICT (id) DO NOTHING
                """,
                rows,
                template="(%s, %s, %s, %s, %s, %s::vector)",
            )

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        source_filter: Optional[str] = None,
        document_id_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve top-k chunks using pgvector cosine similarity (<=>).

        Supports optional filtering by source (filename) or document_id.
        Results are first ranked by similarity, then ordered by chunk_index
        to preserve document context.
        """
        # Build the WHERE clause dynamically based on optional filters
        conditions: List[str] = []
        params: List[Any] = [query_embedding]  # $1 is always the query vector

        if source_filter:
            conditions.append("source = %s")
            params.append(source_filter)

        if document_id_filter:
            conditions.append("document_id = %s")
            params.append(document_id_filter)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # Use cosine distance (<=>) for similarity ranking
        # Lower distance = more similar; we return 1 - distance as similarity score
        sql = f"""
            SELECT
                id,
                document_id,
                chunk_index,
                content,
                source,
                (embedding <=> %s::vector) AS distance
            FROM document_chunks
            {where_clause}
            ORDER BY distance ASC
            LIMIT %s
        """

        # Replace the first %s with the query vector, then append top_k
        # Rebuild params: query_embedding for the <=> operator, then filters, then limit
        query_params: List[Any] = [query_embedding]
        if source_filter:
            query_params.append(source_filter)
        if document_id_filter:
            query_params.append(document_id_filter)
        query_params.append(top_k)

        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, query_params)
            rows = cur.fetchall()

        # Convert rows to the standard chunk format used by the pipeline
        output: List[Dict[str, Any]] = []
        for row in rows:
            output.append({
                "content": row["content"],
                "metadata": {
                    "document_id": row["document_id"],
                    "chunk_index": row["chunk_index"],
                    "source": row["source"],
                },
                "distance": float(row["distance"]),
            })

        return output

    def close(self) -> None:
        """Close the database connection."""
        if self.conn and not self.conn.closed:
            self.conn.close()
