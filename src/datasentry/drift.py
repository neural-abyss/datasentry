"""Deterministic baseline comparison; thresholds are not learned yet."""


def compare(before, after, row_threshold=.2, null_threshold=.1, mean_threshold=.25):
    findings = []
    def emit(kind, column, old, new):
        findings.append(dict(kind=kind, column=column, before=old, after=new))
    a, b = set(before['columns']), set(after['columns'])
    for c in sorted(a-b): emit('column_removed', c, True, False)
    for c in sorted(b-a): emit('column_added', c, False, True)
    n, m = before['row_count'], after['row_count']
    if abs(m-n) > row_threshold * n: emit('row_count_changed', None, n, m)
    for c in sorted(a & b):
        x, y = before['column_profiles'][c], after['column_profiles'][c]
        if x['type'] != y['type'] and 'unknown' not in (x['type'], y['type']):
            emit('type_changed', c, x['type'], y['type'])
        if n and m:
            p, q = before['null_counts'][c]/n, after['null_counts'][c]/m
            if abs(q-p) > null_threshold: emit('null_rate_changed', c, p, q)
        if x['numeric'] and y['numeric']:
            p, q = x['numeric']['mean'], y['numeric']['mean']
            if p is not None and q is not None and abs(q-p) > mean_threshold * abs(p):
                emit('mean_changed', c, p, q)
    return findings
