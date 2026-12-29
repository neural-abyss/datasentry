import argparse
import csv
import json
import sqlite3
import sys

from .freshness import check_freshness
from .profile import profile_csv
from .store import Store


def main():
    parser = argparse.ArgumentParser(
        description="Local dataset reliability monitoring"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("profile").add_argument("path")

    monitor = sub.add_parser("monitor")
    monitor.add_argument("dataset")
    monitor.add_argument("path")

    history = sub.add_parser("history")
    history.add_argument("dataset")

    freshness = sub.add_parser("freshness")
    freshness.add_argument("path")
    freshness.add_argument("column")
    freshness.add_argument(
        "--max-age-hours", type=float, default=24
    )

    for cmd in (monitor, history):
        cmd.add_argument("--db", default="datasentry.sqlite3")

    argv = sys.argv[1:]

    if (
        len(argv) == 1
        and not argv[0].startswith("-")
        and argv[0] not in (
            "profile", "monitor", "history", "freshness"
        )
    ):
        argv = ["profile", *argv]

    args = parser.parse_args(argv)

    try:
        if args.command == "profile":
            result = profile_csv(args.path)

        elif args.command == "monitor":
            result = Store(args.db).record(
                args.dataset, profile_csv(args.path)
            )

        elif args.command == "freshness":
            result = check_freshness(
                args.path,
                args.column,
                args.max_age_hours,
            )

        else:
            result = Store(args.db).history(args.dataset)

        print(json.dumps(result, indent=2, allow_nan=False))

    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
