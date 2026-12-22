"""Step and USD cost budget enforcement for the LangGraph triage agent."""
from __future__ import annotations

from dataclasses import dataclass

# Pricing for gpt-4o-mini (USD per 1M tokens)
INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60


def estimate_cost_usd(prompt_tokens: int, completion_tokens: int) -> float:
    """Compute estimated USD cost for an LLM call."""
    return round(
        (prompt_tokens / 1_000_000) * INPUT_COST_PER_1M
        + (completion_tokens / 1_000_000) * OUTPUT_COST_PER_1M,
        6,
    )


@dataclass
class BudgetTracker:
    """Tracks steps, tokens, and USD cost against configured ceilings."""

    max_steps: int = 12
    max_cost_usd: float = 0.02
    steps: int = 0
    tokens: int = 0
    cost_usd: float = 0.0

    def check_exceeded(self) -> str | None:
        if self.steps >= self.max_steps:
            return f"budget_exceeded: max_steps ({self.max_steps}) reached"
        if self.cost_usd >= self.max_cost_usd:
            return f"budget_exceeded: max_cost_usd ({self.max_cost_usd:.4f}) reached"
        return None
