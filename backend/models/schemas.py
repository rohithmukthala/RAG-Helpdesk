from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    query: str
    user_id: Optional[str] = None


class Citation(BaseModel):
    source: str
    page: int


class EscalationResult(BaseModel):
    ticket_id: Optional[str] = None
    status: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    needs_escalation: bool
    escalation: Optional[EscalationResult] = None


class DocumentInfo(BaseModel):
    name: str
    size_kb: float


class UploadResponse(BaseModel):
    filename: str
    message: str


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]
