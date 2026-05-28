import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str = "Enterprise Trust Readiness Platform API"
    environment: str = "development"
    api_base_path: str = "/api"
    dev_host: str = "127.0.0.1"
    dev_port: int = 8000
    dev_reload: bool = True
    persistence_backend: str = "sqlite"
    state_store_path: Path = Path("apps/api/.data/state-store.sqlite3")
    api_key: str | None = None
    auth_header_name: str = "X-ETRP-API-Key"

    def __post_init__(self) -> None:
        allowed_environments = {"development", "test", "production"}
        if self.environment not in allowed_environments:
            raise ValueError(f"Unsupported environment: {self.environment}")

        allowed_backends = {"file", "sqlite"}
        if self.persistence_backend not in allowed_backends:
            raise ValueError(f"Unsupported persistence backend: {self.persistence_backend}")

        if self.environment == "production" and not self.api_key:
            raise ValueError("Production settings require an API key")

    @property
    def auth_required(self) -> bool:
        return bool(self.api_key)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_name=os.getenv("ETRP_APP_NAME", cls.app_name),
            environment=os.getenv("ETRP_ENVIRONMENT", cls.environment),
            api_base_path=os.getenv("ETRP_API_BASE_PATH", cls.api_base_path),
            dev_host=os.getenv("ETRP_DEV_HOST", cls.dev_host),
            dev_port=int(os.getenv("ETRP_DEV_PORT", str(cls.dev_port))),
            dev_reload=_parse_bool(os.getenv("ETRP_DEV_RELOAD"), cls.dev_reload),
            persistence_backend=os.getenv("ETRP_PERSISTENCE_BACKEND", cls.persistence_backend),
            state_store_path=Path(os.getenv("ETRP_STATE_STORE_PATH", str(cls.state_store_path))),
            api_key=os.getenv("ETRP_API_KEY") or None,
            auth_header_name=os.getenv("ETRP_AUTH_HEADER_NAME", cls.auth_header_name),
        )


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}
