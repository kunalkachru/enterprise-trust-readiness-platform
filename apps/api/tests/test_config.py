import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.app import build_app_metadata
from etrp.config import Settings


class SettingsTests(unittest.TestCase):
    def test_settings_defaults_match_platform_shape(self) -> None:
        settings = Settings()

        self.assertEqual(settings.app_name, "Enterprise Trust Readiness Platform API")
        self.assertEqual(settings.environment, "development")
        self.assertEqual(settings.api_base_path, "/api")
        self.assertEqual(settings.persistence_backend, "sqlite")
        self.assertEqual(settings.state_store_path, Path("apps/api/.data/state-store.sqlite3"))
        self.assertEqual(settings.auth_header_name, "X-ETRP-API-Key")
        self.assertFalse(settings.auth_required)

    def test_app_metadata_reflects_settings(self) -> None:
        metadata = build_app_metadata(Settings())

        self.assertEqual(metadata["name"], "Enterprise Trust Readiness Platform API")
        self.assertEqual(metadata["environment"], "development")
        self.assertEqual(metadata["api_base_path"], "/api")
        self.assertEqual(metadata["auth_header_name"], "X-ETRP-API-Key")
        self.assertEqual(metadata["auth_required"], "false")

    def test_settings_validate_environment_and_backend(self) -> None:
        with self.assertRaises(ValueError):
            Settings(environment="staging")

        with self.assertRaises(ValueError):
            Settings(persistence_backend="redis")

    def test_settings_require_api_key_in_production(self) -> None:
        with self.assertRaises(ValueError):
            Settings(environment="production")

        production_settings = Settings(environment="production", api_key="secret-token")
        self.assertTrue(production_settings.auth_required)

    def test_settings_can_be_built_from_environment(self) -> None:
        with patch.dict(
            os.environ,
            {
                "ETRP_APP_NAME": "Hackathon API",
                "ETRP_ENVIRONMENT": "production",
                "ETRP_API_BASE_PATH": "/trust-api",
                "ETRP_DEV_HOST": "0.0.0.0",
                "ETRP_DEV_PORT": "9001",
                "ETRP_DEV_RELOAD": "false",
                "ETRP_PERSISTENCE_BACKEND": "file",
                "ETRP_STATE_STORE_PATH": "/tmp/etrp-state.json",
                "ETRP_API_KEY": "env-secret",
                "ETRP_AUTH_HEADER_NAME": "X-Hackathon-Key",
            },
            clear=False,
        ):
            settings = Settings.from_env()

        self.assertEqual(settings.app_name, "Hackathon API")
        self.assertEqual(settings.environment, "production")
        self.assertEqual(settings.api_base_path, "/trust-api")
        self.assertEqual(settings.dev_host, "0.0.0.0")
        self.assertEqual(settings.dev_port, 9001)
        self.assertFalse(settings.dev_reload)
        self.assertEqual(settings.persistence_backend, "file")
        self.assertEqual(settings.state_store_path, Path("/tmp/etrp-state.json"))
        self.assertEqual(settings.api_key, "env-secret")
        self.assertEqual(settings.auth_header_name, "X-Hackathon-Key")


if __name__ == "__main__":
    unittest.main()
