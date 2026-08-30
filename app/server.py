import base64
import json
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request

from app.agent import run_incident_async


app = FastAPI(
    title="Autonomous DataOps Engineer",
    version="1.0.0",
)

logger = logging.getLogger("dataops")
logging.basicConfig(level=logging.INFO)


def log_event(event_name: str, **fields):
    """Write structured JSON to stdout for Cloud Logging."""
    payload = {
        "event": event_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **fields,
    }

    print(json.dumps(payload), flush=True)


@app.get("/")
async def health():
    return {
        "service": "autonomous-dataops-agent",
        "status": "healthy",
    }


@app.post("/events/pubsub")
async def pubsub_event(request: Request):

    try:
        envelope = await request.json()

        message = envelope.get("message", {})
        encoded = message.get("data")

        if not encoded:
            log_event(
                "INVALID_PUBSUB_EVENT",
                reason="missing_message_data",
            )

            # Bad message format is not a successful processing.
            raise HTTPException(
                status_code=400,
                detail="Missing Pub/Sub message data",
            )

        incident = json.loads(
            base64.b64decode(encoded).decode("utf-8")
        )

        incident_id = incident.get(
            "incident_id",
            "UNKNOWN",
        )

        log_event(
            "INCIDENT_RECEIVED",
            incident_id=incident_id,
            pipeline=incident.get("pipeline"),
            source=incident.get("source"),
            bucket=incident.get("bucket"),
            object=incident.get("object"),
            reason=incident.get("reason"),
        )

        log_event(
            "AGENT_STARTED",
            incident_id=incident_id,
        )

        result = await run_incident_async(incident)

        # Terminal outcomes are successfully processed.
        if "RECOVERED" in result:

            log_event(
                "INCIDENT_RECOVERED",
                incident_id=incident_id,
            )

            return {
                "status": "PROCESSED",
                "incident_id": incident_id,
                "final_status": "RECOVERED",
                "agent_result": result,
            }

        if "ESCALATED" in result:

            log_event(
                "INCIDENT_ESCALATED",
                incident_id=incident_id,
            )

            return {
                "status": "PROCESSED",
                "incident_id": incident_id,
                "final_status": "ESCALATED",
                "agent_result": result,
            }

        # Agent returned something unexpected.
        log_event(
            "AGENT_UNEXPECTED_RESULT",
            incident_id=incident_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Agent did not return a terminal status",
        )

    except HTTPException:
        raise

    except Exception as exc:

        log_event(
            "INCIDENT_PROCESSING_ERROR",
            error_type=type(exc).__name__,
            error=str(exc),
        )

        # IMPORTANT:
        # 500 tells Pub/Sub this delivery failed,
        # allowing it to retry the message.
        raise HTTPException(
            status_code=500,
            detail="Incident processing failed",
        )
