"""Bounded process-local measurements, keyed by authenticated company."""
from collections import OrderedDict, deque
from math import ceil
from threading import Lock

_windows = OrderedDict()
_lock = Lock()


def record(owner, route, status, duration):
    if owner is None or route == "/api/performance":
        return
    with _lock:
        samples = _windows.setdefault(owner, deque(maxlen=500))
        samples.append((route, status, duration))
        _windows.move_to_end(owner)
        if len(_windows) > 128:
            _windows.popitem(last=False)


def snapshot(owner):
    with _lock:
        samples = list(_windows.get(owner, ()))
    groups = {}
    for route, status, duration in samples:
        groups.setdefault(route, []).append(duration)
    rows = []
    for route, times in groups.items():
        times.sort()
        rows.append({"route": route, "count": len(times), "p95_ms": times[ceil(.95 * len(times)) - 1]})
    return {"requests": len(samples), "errors": sum(status >= 500 for _, status, _ in samples),
            "routes": sorted(rows, key=lambda row: -row["p95_ms"])}
