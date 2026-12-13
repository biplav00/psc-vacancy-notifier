import json
from pathlib import Path


class SeenStore:
    """Keys of vacancies already notified, kept in a JSON file (committed back by CI)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> set[str]:
        return set(json.loads(self.path.read_text())) if self.path.exists() else set()

    def save(self, keys: set[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(sorted(keys), ensure_ascii=False, indent=0) + "\n")
        tmp.replace(self.path)  # atomic: a crash never leaves a half-written file
