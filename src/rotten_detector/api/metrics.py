import threading
from collections import defaultdict, deque


_WINDOW = 10_000


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: dict[str, int] = defaultdict(int)
        self._latencies: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=_WINDOW)
        )

    def record(self, endpoint: str, duration_ms: float) -> None:
        with self._lock:
            self._counts[endpoint] += 1
            self._latencies[endpoint].append(duration_ms)

    def snapshot(self) -> dict[str, dict[str, float | int | None]]:
        with self._lock:
            result: dict[str, dict[str, float | int | None]] = {}
            for endpoint, count in self._counts.items():
                lat = sorted(self._latencies[endpoint])
                result[endpoint] = {
                    "count": count,
                    "p50_ms": _quantile(lat, 0.50),
                    "p95_ms": _quantile(lat, 0.95),
                    "p99_ms": _quantile(lat, 0.99),
                }
            return result

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()
            self._latencies.clear()


def _quantile(sorted_values: list[float], q: float) -> float | None:
    if not sorted_values:
        return None
    # Линейная интерполяция (как у numpy.percentile с method="linear")
    pos = (len(sorted_values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


registry = MetricsRegistry()
