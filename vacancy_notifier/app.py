from typing import Callable, Protocol

from .models import Vacancy
from .store import SeenStore


class Source(Protocol):
    name: str

    def fetch(self) -> list[Vacancy]: ...


class Notifier(Protocol):
    def notify(self, vacancies: list[Vacancy]) -> None:
        """Send new vacancies; an empty list means 'nothing new'."""


def run(
    sources: list[Source],
    notifiers: list[Notifier],
    store: SeenStore,
    dry_run: bool = False,
    log: Callable[[str], None] = print,
) -> list[Vacancy]:
    seen = store.load()
    new: list[Vacancy] = []
    seeded = False
    for src in sources:
        items = {v.key: v for v in src.fetch()}  # dedupe within one fetch
        if not any(k.startswith(f"{src.name}:") for k in seen):
            # First run for this source: remember everything, notify nothing (no flood).
            seen |= items.keys()
            seeded = True
            log(f"{src.name}: first run, seeded {len(items)} vacancies")
            continue
        fresh = [v for k, v in items.items() if k not in seen]
        log(f"{src.name}: {len(fresh)} new")
        new += fresh

    if dry_run:
        for v in new:
            log(f"  [{v.source}] {v.title} — {v.organization} ({v.id})")
        return new

    if new or not seeded:
        # shortcut: if a later notifier fails, earlier ones resend next run (duplicates, never misses).
        for n in notifiers:
            n.notify(new)
    store.save(seen | {v.key for v in new})  # only reached when every notify succeeded
    return new
