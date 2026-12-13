import argparse
import os

from .app import run
from .notifiers import NOTIFIERS
from .sources import SOURCES
from .store import SeenStore


def main() -> None:
    p = argparse.ArgumentParser(prog="vacancy_notifier", description="Notify about new vacancies.")
    p.add_argument("--dry-run", action="store_true", help="print new vacancies; send and save nothing")
    p.add_argument("--state", default="state/seen.json", help="seen-vacancies file")
    args = p.parse_args()

    # Comma-separated names from the registries, e.g. SOURCES=psc NOTIFIERS=discord
    sources = [SOURCES[n]() for n in os.environ.get("SOURCES", "psc").split(",")]
    notifiers = [] if args.dry_run else [NOTIFIERS[n]() for n in os.environ.get("NOTIFIERS", "discord").split(",")]
    run(sources, notifiers, SeenStore(args.state), dry_run=args.dry_run)


if __name__ == "__main__":
    main()
