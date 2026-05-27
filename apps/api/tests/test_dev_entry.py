import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.config import Settings
from etrp.dev import build_uvicorn_config


class DevEntryTests(unittest.TestCase):
    def test_uvicorn_config_uses_app_factory_and_settings(self) -> None:
        config = build_uvicorn_config(
            Settings(
                app_name="Enterprise Trust Readiness Platform API",
                environment="development",
                api_base_path="/api",
                dev_host="127.0.0.1",
                dev_port=9000,
                dev_reload=True,
            )
        )

        self.assertEqual(config["app"], "etrp.app:create_app")
        self.assertTrue(config["factory"])
        self.assertEqual(config["host"], "127.0.0.1")
        self.assertEqual(config["port"], 9000)
        self.assertTrue(config["reload"])


if __name__ == "__main__":
    unittest.main()
