from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_env: str = "development"
    database_url: str = "sqlite:///./relayops.db"
    bootstrap_api_key: str = ""
    demo_tenant_name: str = "Acme Demo"
    webhook_max_skew_seconds: int = 300
    llm_provider: str = "rules"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            database_url=os.getenv("DATABASE_URL", "sqlite:///./relayops.db"),
            bootstrap_api_key=os.getenv("FDE_BOOTSTRAP_API_KEY", ""),
            demo_tenant_name=os.getenv("FDE_DEMO_TENANT_NAME", "Acme Demo"),
            webhook_max_skew_seconds=int(os.getenv("FDE_WEBHOOK_MAX_SKEW_SECONDS", "300")),
            llm_provider=os.getenv("LLM_PROVIDER", "rules").lower(),
            llm_base_url=os.getenv("LLM_BASE_URL", "").rstrip("/"),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_model=os.getenv("LLM_MODEL", ""),
        )
