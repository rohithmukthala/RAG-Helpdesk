import logging
import os
from datetime import datetime, timezone

import httpx

from backend.models.schemas import EscalationResult

logger = logging.getLogger(__name__)

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")
N8N_TIMEOUT = float(os.getenv("N8N_TIMEOUT", "10"))


async def trigger_escalation(
    query: str,
    answer: str,
    user_id: str | None = None,
) -> EscalationResult | None:
    if not N8N_WEBHOOK_URL:
        logger.warning("N8N_WEBHOOK_URL not set — skipping escalation")
        return None

    payload = {
        "query": query,
        "answer": answer,
        "user_id": user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    try:
        async with httpx.AsyncClient(timeout=N8N_TIMEOUT) as client:
            response = await client.post(N8N_WEBHOOK_URL, json=payload)
            response.raise_for_status()
            data = response.json()
            logger.info("n8n escalation triggered: %s", data)
            return EscalationResult(
                ticket_id=data.get("ticket_id"),
                status=data.get("status", "created"),
            )
    except httpx.HTTPStatusError as e:
        logger.error("n8n webhook returned error: %s", e.response.text)
    except Exception as e:
        logger.error("Failed to trigger n8n webhook: %s", e)

    return EscalationResult(status="failed")
