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
