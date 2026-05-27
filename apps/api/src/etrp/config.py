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
