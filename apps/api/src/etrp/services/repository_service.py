from etrp.domain.models import Repository


class RepositoryService:
    def __init__(self) -> None:
        self._next_id = 1

    def register_repository(self, name: str, source: str, default_branch: str) -> Repository:
        repository = Repository(
            id=f"repo_{self._next_id}",
            name=name,
            source=source,
            default_branch=default_branch,
        )
        self._next_id += 1
        return repository
