import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.services.repository_service import RepositoryService
from etrp.services.scan_service import ScanService


class ScanServiceTests(unittest.TestCase):
    def test_repository_service_registers_repository(self) -> None:
        service = RepositoryService()

        repository = service.register_repository(
            name="demo-repo",
            source="github",
            default_branch="main",
        )

        self.assertEqual(repository.name, "demo-repo")
        self.assertEqual(repository.id, "repo_1")

    def test_scan_service_creates_pending_scan_for_repository(self) -> None:
        repository_service = RepositoryService()
        scan_service = ScanService()
        repository = repository_service.register_repository(
            name="demo-repo",
            source="github",
            default_branch="main",
        )

        scan = scan_service.create_scan(repository.id)

        self.assertEqual(scan.repository_id, repository.id)
        self.assertEqual(scan.status, "pending")
        self.assertEqual(scan.id, "scan_1")


if __name__ == "__main__":
    unittest.main()
