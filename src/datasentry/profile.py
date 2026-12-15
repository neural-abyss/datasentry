"""Streaming CSV profiles with bounded distinct-value tracking."""
import csv
import math
from pathlib import Path
from datetime import date


def infer(value):
    if value.lower() in ('true', 'false'):
        return 'boolean', None
    try:
        n = float(value)
        if math.isfinite(n):
            return ('integer' if value.lstrip('+-').isdigit() else 'float'), n
    except (ValueError, OverflowError):
        pass
    try:
        date.fromisoformat(value)
        return 'date', None
    except ValueError:
        return 'string', None


class Column:
    def __init__(self):
        self.types = set()
        self.values = set()
        self.truncated = False
        self.n = 0
        self.mean = self.m2 = 0.0
        self.low = self.high = None

    def add(self, value):
        kind, number = infer(value)
        self.types.add(kind)
        if len(self.values) < 10000:
            self.values.add(value)
        elif value not in self.values:
            self.truncated = True
        if number is not None:
            self.n += 1
            delta = number - self.mean
            self.mean += delta / self.n
            self.m2 += delta * (number - self.mean)
            self.low = number if self.low is None else min(self.low, number)
            self.high = number if self.high is None else max(self.high, number)

    def result(self):
        kind = 'unknown' if not self.types else next(iter(self.types)) if len(self.types) == 1 else 'float' if self.types <= {'integer', 'float'} else 'mixed'
        stats = None
        if self.n and kind in ('integer', 'float'):
            stats = {k: v if math.isfinite(v) else None for k, v in {'min': self.low, 'max': self.high, 'mean': self.mean, 'stddev': math.sqrt(max(0, self.m2 / self.n))}.items()}
        return {'type': kind, 'distinct_count': len(self.values), 'distinct_truncated': self.truncated, 'numeric': stats}


def profile_csv(path: str | Path) -> dict:
    with open(path, encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, strict=True)
        columns = next(reader, None)
        if not columns or any(not c.strip() for c in columns) or len(set(columns)) != len(columns):
            raise ValueError('CSV requires unique, nonempty column names')
        missing = dict.fromkeys(columns, 0)
        accum = {c: Column() for c in columns}
        count = 0
        for row in reader:
            if len(row) != len(columns):
                raise ValueError(f'Invalid column count at line {reader.line_num}')
            count += 1
            for name, value in zip(columns, row):
                if not value.strip():
                    missing[name] += 1
                else:
                    accum[name].add(value.strip())
    return {'row_count': count, 'columns': columns, 'null_counts': missing, 'column_profiles': {c: accum[c].result() for c in columns}}
