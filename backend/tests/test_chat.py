import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


MOCK_RAG_RESULT = {
    "answer": "You can reset your password on the login page.",
    "needs_escalation": False,
    "citations": [
        MagicMock(source="manual.pdf", page=4),
    ],
}

MOCK_RAG_ESCALATION = {
    "answer": "I could not find enough information to help you.",
    "needs_escalation": True,
    "citations": [],
}


@patch("backend.api.routes.query_rag", return_value=MOCK_RAG_RESULT)
def test_chat_returns_answer(mock_rag):
    response = client.post("/api/chat", json={"query": "How do I reset my password?"})
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "You can reset your password on the login page."
    assert data["needs_escalation"] is False
    assert data["escalation"] is None


@patch("backend.api.routes.trigger_escalation", new_callable=AsyncMock)
@patch("backend.api.routes.query_rag", return_value=MOCK_RAG_ESCALATION)
def test_chat_triggers_escalation(mock_rag, mock_n8n):
    mock_n8n.return_value = MagicMock(ticket_id="TICKET-001", status="created")
    response = client.post("/api/chat", json={"query": "I need human help", "user_id": "user123"})
    assert response.status_code == 200
    data = response.json()
    assert data["needs_escalation"] is True
    mock_n8n.assert_awaited_once()


def test_chat_rejects_empty_query():
    response = client.post("/api/chat", json={"query": "   "})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
