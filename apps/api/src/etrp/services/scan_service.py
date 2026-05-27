from etrp.domain.models import Scan


class ScanService:
    def __init__(self) -> None:
        self._next_id = 1

    def create_scan(self, repository_id: str) -> Scan:
        scan = Scan(id=f"scan_{self._next_id}", repository_id=repository_id)
        self._next_id += 1
        return scan
