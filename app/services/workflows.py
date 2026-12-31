from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import AuditLog, InboundEvent, WorkflowRun
from app.services.classifier import TriageService
from app.services.connectors import DemoConnector


def write_audit(db: Session, tenant_id: str, actor: str, action: str,
                resource_type: str, resource_id: str, details: dict | None = None) -> None:
    db.add(AuditLog(
        tenant_id=tenant_id, actor=actor, action=action, resource_type=resource_type,
        resource_id=resource_id, details=details or {},
    ))


def process_event(db: Session, event: InboundEvent, settings: Settings) -> WorkflowRun:
    existing = db.query(WorkflowRun).filter(WorkflowRun.event_id == event.id).first()
    if existing:
        return existing
    decision, provider = TriageService(settings).classify(event.event_type, event.payload)
    requires_approval = (
        decision.recommended_action != "queue_for_manual_review"
        or decision.priority in {"high", "critical"}
    )
    run = WorkflowRun(
        tenant_id=event.tenant_id, event_id=event.id,
        status="pending_approval" if requires_approval else "completed",
        decision={**decision.model_dump(), "provider": provider,
                  "requires_approval": requires_approval},
    )
    db.add(run)
    db.flush()  # Assign the generated run ID before the audit record references it.
    event.status = "processed"
    event.processed_at = datetime.now(timezone.utc)
    if not requires_approval:
        run.execution_result = DemoConnector().execute(
            decision.recommended_action, event.id, event.payload
        )
        run.completed_at = datetime.now(timezone.utc)
        audit_action = "workflow.auto_completed"
    else:
        audit_action = "workflow.approval_required"
    write_audit(db, event.tenant_id, "system", audit_action, "workflow_run",
                run.id, {"action": decision.recommended_action})
    db.commit()
    db.refresh(run)
    return run


def approve_run(db: Session, tenant_id: str, run: WorkflowRun,
                actor: str, note: str | None) -> WorkflowRun:
    if run.tenant_id != tenant_id:
        raise LookupError("Workflow run not found")
    if run.status != "pending_approval":
        raise ValueError("Only pending workflows can be approved")
    action = run.decision["recommended_action"]
    result = DemoConnector().execute(action, run.event_id, run.event.payload)
    run.status = "completed"
    run.execution_result = {**result, "approved_by": actor, "approval_note": note}
    run.completed_at = datetime.now(timezone.utc)
    write_audit(db, tenant_id, actor, "workflow.approved_and_executed",
                "workflow_run", run.id, {"action": action, "note": note})
    db.commit()
    db.refresh(run)
    return run
