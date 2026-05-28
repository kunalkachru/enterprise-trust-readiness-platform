import os
import sys
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
