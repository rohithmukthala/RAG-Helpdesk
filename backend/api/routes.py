import logging
import os
import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File

from backend.models.schemas import (
    ChatRequest, ChatResponse,
    UploadResponse, DocumentsResponse, DocumentInfo,
)
from backend.services.rag_service import query_rag, reset_vectorstore, list_documents, PDF_DIR
from backend.services.n8n_service import trigger_escalation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty")

    logger.info("Chat request from user=%s query=%s", request.user_id, request.query[:80])

    try:
        result = query_rag(request.query)
    except Exception as e:
        logger.exception("RAG pipeline error")
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {e}") from e

    escalation = None
    if result["needs_escalation"]:
        escalation = await trigger_escalation(
            query=request.query,
            answer=result["answer"],
            user_id=request.user_id,
        )

    return ChatResponse(
        answer=result["answer"],
        citations=result["citations"],
        needs_escalation=result["needs_escalation"],
        escalation=escalation,
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    pdf_dir = Path(PDF_DIR)
    pdf_dir.mkdir(parents=True, exist_ok=True)

    dest = pdf_dir / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    logger.info("Uploaded PDF: %s", file.filename)
    reset_vectorstore()

    return UploadResponse(filename=file.filename, message="Uploaded and indexed successfully")


@router.get("/documents", response_model=DocumentsResponse)
def get_documents() -> DocumentsResponse:
    docs = [DocumentInfo(**d) for d in list_documents()]
    return DocumentsResponse(documents=docs)
