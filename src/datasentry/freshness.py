"""Streaming timestamp-based CSV freshness checks."""

import csv
import math
from datetime import datetime, timezone
from pathlib import Path


def check_freshness(
    path: str | Path,
    column: str,
    max_age_hours: float,
    *,
    now: datetime | None = None,
) -> dict:
    """Check the latest valid ISO timestamp against a maximum age."""
    if not math.isfinite(max_age_hours) or max_age_hours < 0:
        raise ValueError("max_age_hours must be finite and nonnegative")

    now = datetime.now(timezone.utc) if now is None else now
    if now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")

    latest = None
    valid = missing = invalid = 0

    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        columns = next(reader, None)

        if (
            not columns
            or any(not c.strip() for c in columns)
            or len(set(columns)) != len(columns)
        ):
            raise ValueError("CSV requires unique, nonempty column names")

        if column not in columns:
            raise ValueError(f"Unknown timestamp column: {column}")

        index = columns.index(column)

        for row in reader:
            if len(row) != len(columns):
                raise ValueError(
                    f"Invalid column count at line {reader.line_num}"
                )

            value = row[index].strip()

            if not value:
                missing += 1
                continue

            try:
                if value.endswith("Z"):
                    value = value[:-1] + "+00:00"

                timestamp = datetime.fromisoformat(value)

                if timestamp.utcoffset() is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)

                timestamp = timestamp.astimezone(timezone.utc)

            except (ValueError, OverflowError):
                invalid += 1
                continue

            valid += 1

            if latest is None or timestamp > latest:
                latest = timestamp

    age = (
        None
        if latest is None
        else (now - latest).total_seconds() / 3600
    )

    if age is None:
        status = "unknown"
    elif age < 0:
        status = "future_timestamp"
    elif age > max_age_hours:
        status = "stale"
    else:
        status = "fresh"

    return {
        "column": column,
        "status": status,
        "latest_timestamp": (
            latest.isoformat() if latest is not None else None
        ),
        "age_hours": age,
        "max_age_hours": max_age_hours,
        "valid_count": valid,
        "missing_count": missing,
        "invalid_count": invalid,
    }
