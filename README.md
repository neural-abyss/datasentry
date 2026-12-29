# DataSentry

A local data reliability engine that profiles datasets, stores historical observations and detects changes between pipeline runs. The long-term goal is to explain incidents through lineage and adaptive anomaly detection.

## Quick start (Python 3.10+)

```sh
python -m pip install -e .
datasentry profile examples/orders.csv
datasentry monitor orders examples/orders.csv
datasentry monitor orders examples/orders_incident.csv
datasentry history orders
python -m unittest discover -s tests -v
```

The first monitor run establishes a baseline. The second reports drift and stores a new snapshot. Subsequent runs compare against the immediately preceding snapshot. Use `--db PATH` to select a separate SQLite database.

## Architecture

- `profile.py`: streaming CSV validation, type inference, Welford numerical statistics and capped distinct counts.
- `drift.py`: deterministic comparison of schema, row count, null rates and means.
- `store.py`: transactional SQLite snapshot history, isolated by dataset name.
- `cli.py`: JSON command-line interface.

Default thresholds: row count changes over 20%, null rate changes over 10 percentage points, mean changes over 25% of absolute baseline mean. A zero baseline flags any nonzero change. Schema changes are always reported except transitions to/from unknown inferred types. These are heuristic alerts, not proof of failure.

## Limitations and roadmap

CSV only; no runtime dependencies. Blank fields are missing; literal NULL is not. Inferred types are heuristic (numeric identifiers may be treated as numbers). Distinct counts are lower bounds after 10,000 unique values per column; memory also depends on value length. Numeric statistics use floating point. No raw records are persisted, but profiles may contain sensitive aggregate information. History is unbounded and the latest snapshot becomes the next baseline even after an incident.

## Data freshness monitoring

Check whether a CSV dataset has been updated within an
acceptable time window.

```bash
datasentry freshness path/to/data.csv updated_at --max-age-hours 24
```

Freshness checks return one of four statuses:

- `fresh`: the latest timestamp is within the threshold.
- `stale`: the latest timestamp exceeds the maximum age.
- `unknown`: no valid timestamps were found.
- `future_timestamp`: the latest timestamp is in the future.

ISO timestamps are normalized to UTC. Timestamps without
timezone information are assumed to be UTC. Missing and
invalid values are counted separately.

Freshness checks use streaming CSV processing and require
no additional dependencies.

Next steps:
1. Version profile schemas, configure thresholds, support approved baselines and retention.
2. Add database and Parquet adapters and bounded-memory sketches.
3. Learn seasonal anomaly thresholds and evaluate false positives.
4. Model transformation lineage and downstream impact.
5. Rank root causes and correlate incidents.
6. Propose repairs with explicit approval, validation and rollback.
7. Integrate orchestration tools and a monitoring dashboard.

Early prototype developed with AI assistance. No software license selected yet. Review before publishing or submitting to any external program.
