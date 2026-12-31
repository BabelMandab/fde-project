from datetime import datetime, timezone


ALLOWED_ACTIONS = {
    "create_support_task", "notify_billing_team", "queue_for_manual_review"
}


class DemoConnector:
    """Safe simulator. Replace with a customer-approved connector adapter."""

    def execute(self, action: str, event_id: str, context: dict) -> dict:
        if action not in ALLOWED_ACTIONS:
            raise ValueError("Action is not available in the demo connector")
        return {
            "connector": "demo", "action": action, "event_id": event_id,
            "outcome": "simulated",
            "message": "No external customer system was contacted.",
            "executed_at": datetime.now(timezone.utc).isoformat(),
        }
