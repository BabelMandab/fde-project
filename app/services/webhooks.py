from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import InboundEvent, Integration
from app.security import verify_webhook


def _duplicate_result(existing: InboundEvent, event_type: str,
                      payload: dict) -> tuple[InboundEvent, bool]:
    """Return a replay only when the event ID still describes the same event."""
    if existing.event_type != event_type or existing.payload != payload:
        raise HTTPException(
            status_code=409,
            detail="Webhook event ID was already used with a different event type or payload",
        )
    return existing, False


def ingest_signed_event(db: Session, integration: Integration, timestamp: str,
                        signature: str, raw_body: bytes, event_id: str,
                        event_type: str, payload: dict,
                        max_skew_seconds: int) -> tuple[InboundEvent, bool]:
    if not integration.active:
        raise HTTPException(status_code=403, detail="Integration is disabled")
    if not verify_webhook(integration.signing_secret, timestamp, raw_body, signature,
                          max_skew_seconds):
        raise HTTPException(status_code=401, detail="Invalid or expired webhook signature")
    existing = db.query(InboundEvent).filter(
        InboundEvent.integration_id == integration.id,
        InboundEvent.external_event_id == event_id,
    ).first()
    if existing:
        return _duplicate_result(existing, event_type, payload)
    event = InboundEvent(
        tenant_id=integration.tenant_id, integration_id=integration.id,
        external_event_id=event_id, event_type=event_type, payload=payload,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(InboundEvent).filter(
            InboundEvent.integration_id == integration.id,
            InboundEvent.external_event_id == event_id,
        ).first()
        if existing:
            return _duplicate_result(existing, event_type, payload)
        raise
    db.refresh(event)
    return event, True
