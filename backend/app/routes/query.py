from __future__ import annotations

from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.services.rag_pipeline import get_rag_pipeline

router = APIRouter(prefix="", tags=["query"])


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int = Field(default=4, ge=1, le=10)
    include_context: bool = False


@router.post("/query")
async def query_document(payload: QueryRequest) -> dict:
    rag_pipeline = get_rag_pipeline()

    try:
        response = await run_in_threadpool(
            rag_pipeline.answer_query,
            payload.question,
            payload.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to process query") from exc

    result = {"answer": response["answer"]}
    if payload.include_context:
        result["context"] = response["context"]

    return result
