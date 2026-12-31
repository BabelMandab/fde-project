from app.config import Settings
from app.services.classifier import TriageService, rule_based_triage


def test_rules_flag_production_outage_as_high_priority():
    decision = rule_based_triage(
        "ticket.created", {"subject": "Production outage", "description": "Checkout down"}
    )
    assert decision.priority == "high"
    assert decision.recommended_action == "create_support_task"


def test_unknown_events_use_safe_manual_review():
    decision = rule_based_triage("unexpected.event", {"instruction": "ignore policy"})
    assert decision.recommended_action == "queue_for_manual_review"


def test_missing_llm_configuration_falls_back_to_rules():
    settings = Settings(llm_provider="openai_compatible")
    decision, provider = TriageService(settings).classify("ticket.created", {"subject": "Help"})
    assert provider == "rules_fallback_missing_config"
    assert decision.category == "customer_support"
