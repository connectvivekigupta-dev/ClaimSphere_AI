"""In-memory + Prometheus-compatible metrics for ClaimSphere AI."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MetricsStore:
    runs_total: int = 0
    errors_total: int = 0
    tokens_total: int = 0
    cost_usd_total: float = 0.0
    guard_hits: dict[str, int] = field(default_factory=dict)
    latencies_ms: list[int] = field(default_factory=list)

    def record_run(self, tokens: int, cost_usd: float, latency_ms: int, guard_codes: list[str], error: bool = False) -> None:
        self.runs_total += 1
        if error:
            self.errors_total += 1
        self.tokens_total += tokens
        self.cost_usd_total = round(self.cost_usd_total + cost_usd, 6)
        self.latencies_ms.append(latency_ms)
        for code in guard_codes:
            self.guard_hits[code] = self.guard_hits.get(code, 0) + 1

    def to_prometheus_text(self) -> str:
        avg_lat = sum(self.latencies_ms) / len(self.latencies_ms) if self.latencies_ms else 0.0
        lines = [
            f"claimsphere_runs_total {self.runs_total}",
            f"claimsphere_errors_total {self.errors_total}",
            f"claimsphere_tokens_total {self.tokens_total}",
            f"claimsphere_cost_usd_total {self.cost_usd_total:.6f}",
            f"claimsphere_latency_ms_avg {avg_lat:.2f}",
        ]
        for code, count in sorted(self.guard_hits.items()):
            lines.append(f'claimsphere_guard_hits_total{{code="{code}"}} {count}')
        return "\n".join(lines) + "\n"

    def to_json(self) -> dict:
        sorted_lat = sorted(self.latencies_ms)
        p50 = sorted_lat[len(sorted_lat) // 2] if sorted_lat else 0
        p95 = sorted_lat[int(len(sorted_lat) * 0.95)] if sorted_lat else 0
        return {
            "runs_total": self.runs_total,
            "errors_total": self.errors_total,
            "tokens_total": self.tokens_total,
            "cost_usd_total": self.cost_usd_total,
            "guard_hits": self.guard_hits,
            "p50_latency_ms": p50,
            "p95_latency_ms": p95,
        }


METRICS = MetricsStore()
