import json
import secrets
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_tenant
from app.models import AuditLog, InboundEvent, Integration, Tenant, WorkflowRun
from app.schemas import ApprovalRequest, DemoEventRequest, IntegrationCreateRequest
from app.services.webhooks import ingest_signed_event
from app.services.workflows import approve_run, process_event, write_audit

router = APIRouter(prefix="/api/v1")


def serialize_event(event: InboundEvent) -> dict:
    return {
        "id": event.id, "external_event_id": event.external_event_id,
        "event_type": event.event_type, "payload": event.payload,
        "status": event.status, "received_at": event.received_at.isoformat(),
        "processed_at": event.processed_at.isoformat() if event.processed_at else None,
    }


def serialize_run(run: WorkflowRun) -> dict:
    return {
        "id": run.id, "event_id": run.event_id, "event_type": run.event.event_type,
        "status": run.status, "decision": run.decision,
        "execution_result": run.execution_result, "created_at": run.created_at.isoformat(),
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


def background_process(app, event_id: str) -> None:
    db = app.state.session_factory()
    try:
        event = db.query(InboundEvent).filter(InboundEvent.id == event_id).first()
        if event and event.status == "pending":
            process_event(db, event, app.state.settings)
    finally:
        db.close()


@router.get("/dashboard")
def dashboard(tenant: Tenant = Depends(require_tenant), db: Session = Depends(get_db)):
    events = db.query(InboundEvent).filter(InboundEvent.tenant_id == tenant.id)
    runs = db.query(WorkflowRun).filter(WorkflowRun.tenant_id == tenant.id)
    recent = events.order_by(InboundEvent.received_at.desc()).limit(8).all()
    return {
        "tenant": tenant.name, "events_total": events.count(),
        "events_pending": events.filter(InboundEvent.status == "pending").count(),
        "workflows_total": runs.count(),
        "approvals_pending": runs.filter(WorkflowRun.status == "pending_approval").count(),
        "workflows_completed": runs.filter(WorkflowRun.status == "completed").count(),
        "events_recent": [serialize_event(item) for item in recent],
    }


@router.get("/events")
def list_events(limit: int = 50, tenant: Tenant = Depends(require_tenant),
                db: Session = Depends(get_db)):
    items = db.query(InboundEvent).filter(
        InboundEvent.tenant_id == tenant.id
    ).order_by(InboundEvent.received_at.desc()).limit(min(max(limit, 1), 100)).all()
    return {"items": [serialize_event(item) for item in items]}


@router.post("/demo/events", status_code=status.HTTP_201_CREATED)
def create_demo_event(body: DemoEventRequest, request: Request,
                      tenant: Tenant = Depends(require_tenant),
                      db: Session = Depends(get_db)):
    event = InboundEvent(
        tenant_id=tenant.id, external_event_id=body.external_event_id or f"demo-{uuid4()}",
        event_type=body.event_type, payload=body.payload,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    run = process_event(db, event, request.app.state.settings)
    return {"event": serialize_event(event), "workflow": serialize_run(run)}


@router.get("/workflow-runs")
def list_workflow_runs(limit: int = 50, tenant: Tenant = Depends(require_tenant),
                       db: Session = Depends(get_db)):
    items = db.query(WorkflowRun).filter(
        WorkflowRun.tenant_id == tenant.id
    ).order_by(WorkflowRun.created_at.desc()).limit(min(max(limit, 1), 100)).all()
    return {"items": [serialize_run(item) for item in items]}


@router.post("/workflow-runs/{run_id}/approve")
def approve_workflow(run_id: str, body: ApprovalRequest,
                     tenant: Tenant = Depends(require_tenant),
                     db: Session = Depends(get_db)):
    run = db.query(WorkflowRun).filter(
        WorkflowRun.id == run_id, WorkflowRun.tenant_id == tenant.id
    ).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    try:
        approved = approve_run(db, tenant.id, run, "tenant_api_key", body.note)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return serialize_run(approved)


@router.get("/integrations")
def list_integrations(tenant: Tenant = Depends(require_tenant), db: Session = Depends(get_db)):
    items = db.query(Integration).filter(Integration.tenant_id == tenant.id).all()
    return {"items": [{
        "id": item.id, "name": item.name, "provider": item.provider,
        "active": item.active, "created_at": item.created_at.isoformat(),
    } for item in items]}


@router.post("/integrations", status_code=status.HTTP_201_CREATED)
def create_integration(body: IntegrationCreateRequest,
                       tenant: Tenant = Depends(require_tenant),
                       db: Session = Depends(get_db)):
    secret = secrets.token_urlsafe(32)
    integration = Integration(
        tenant_id=tenant.id, name=body.name, provider=body.provider, signing_secret=secret
    )
    db.add(integration)
    db.flush()  # Assign the integration ID before the audit record references it.
    write_audit(db, tenant.id, "tenant_api_key", "integration.created",
                "integration", integration.id, {"provider": body.provider})
    db.commit()
    db.refresh(integration)
    return {
        "id": integration.id, "name": integration.name, "provider": integration.provider,
        "signing_secret": secret, "webhook_path": f"/api/v1/webhooks/{integration.id}",
        "secret_display_warning": "Store this secret now; it is shown only once.",
    }


@router.post("/webhooks/{integration_id}", status_code=status.HTTP_202_ACCEPTED)
async def receive_webhook(integration_id: str, request: Request,
                          background_tasks: BackgroundTasks,
                          x_webhook_timestamp: str | None = Header(default=None),
                          x_webhook_signature: str | None = Header(default=None),
                          x_event_id: str | None = Header(default=None),
                          x_event_type: str | None = Header(default=None),
                          db: Session = Depends(get_db)):
    integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if integration is None:
        raise HTTPException(status_code=404, detail="Integration not found")
    raw_body = await request.body()
    if len(raw_body) > 1024 * 1024:
        raise HTTPException(status_code=413, detail="Webhook payload too large")
    if not all((x_webhook_timestamp, x_webhook_signature, x_event_id, x_event_type)):
        raise HTTPException(status_code=400, detail="Required webhook headers are missing")
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Webhook body must be valid JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook body must be a JSON object")
    event, created = ingest_signed_event(
        db, integration, x_webhook_timestamp, x_webhook_signature, raw_body,
        x_event_id, x_event_type, payload,
        request.app.state.settings.webhook_max_skew_seconds,
    )
    if created:
        background_tasks.add_task(background_process, request.app, event.id)
    return {"accepted": True, "duplicate": not created, "event_id": event.id, "status": event.status}


@router.get("/audit")
def list_audit(limit: int = 50, tenant: Tenant = Depends(require_tenant),
               db: Session = Depends(get_db)):
    rows = db.query(AuditLog).filter(
        AuditLog.tenant_id == tenant.id
    ).order_by(AuditLog.created_at.desc()).limit(min(max(limit, 1), 100)).all()
    return {"items": [{
        "id": row.id, "actor": row.actor, "action": row.action,
        "resource_type": row.resource_type, "resource_id": row.resource_id,
        "details": row.details, "created_at": row.created_at.isoformat(),
    } for row in rows]}
