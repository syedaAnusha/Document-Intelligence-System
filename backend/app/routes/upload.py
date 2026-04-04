from __future__ import annotations

from io import BytesIO

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pypdf import PdfReader

from app.services.rag_pipeline import get_rag_pipeline

router = APIRouter(prefix="", tags=["upload"])
SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".text"}


def _extract_text_from_file(file_name: str, file_content: bytes) -> str:
    lower_name = file_name.lower()

    if lower_name.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)

    return file_content.decode("utf-8", errors="ignore")


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name")

    if not any(file.filename.lower().endswith(ext) for ext in SUPPORTED_EXTENSIONS):
        raise HTTPException(status_code=400, detail="Only PDF and text files are supported")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        extracted_text = await run_in_threadpool(_extract_text_from_file, file.filename, file_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to extract text: {exc}") from exc

    rag_pipeline = get_rag_pipeline()

    try:
        indexing_result = await run_in_threadpool(
            rag_pipeline.index_document,
            extracted_text,
            file.filename,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to index document") from exc

    return {
        "message": "Document uploaded and indexed successfully",
        "filename": file.filename,
        "document_id": indexing_result["document_id"],
        "chunk_count": indexing_result["chunk_count"],
    }
