"""Model price table and cost math.

List prices are a snapshot and drift; this table is the single place to update them.
Prices are USD per 1M tokens and are split input/output, because the two differ by up
to 5x and a blended rate misprices output-heavy agents badly.

Lookup is longest-prefix, so dated or suffixed deployment names
(``gpt-4o-2024-08-06``, ``gemini-1.5-pro-002``) resolve without new entries.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPrice:
    input_per_1m: float
    output_per_1m: float

    @property
    def blended_per_1k(self) -> float:
        """Single rate for when the input/output split is unknown (assumes 3:1)."""
        return (self.input_per_1m * 0.75 + self.output_per_1m * 0.25) / 1000


PRICES: dict[str, ModelPrice] = {
    # Google
    "gemini-3.1-flash-lite": ModelPrice(0.10, 0.40),
    "gemini-3.1-flash": ModelPrice(0.30, 2.50),
    "gemini-3.1-pro": ModelPrice(1.25, 10.00),
    "gemini-2.0-flash-lite": ModelPrice(0.075, 0.30),
    "gemini-2.0-flash": ModelPrice(0.10, 0.40),
    "gemini-1.5-flash": ModelPrice(0.075, 0.30),
    "gemini-1.5-pro": ModelPrice(1.25, 5.00),
    # OpenAI
    "gpt-4o-mini": ModelPrice(0.15, 0.60),
    "gpt-4o": ModelPrice(2.50, 10.00),
    "gpt-4-turbo": ModelPrice(10.00, 30.00),
    "gpt-4": ModelPrice(30.00, 60.00),
    "gpt-3.5-turbo": ModelPrice(0.50, 1.50),
    "o1-mini": ModelPrice(1.10, 4.40),
    "o1": ModelPrice(15.00, 60.00),
    # Anthropic
    "claude-3-5-haiku": ModelPrice(0.80, 4.00),
    "claude-3-5-sonnet": ModelPrice(3.00, 15.00),
    "claude-3-7-sonnet": ModelPrice(3.00, 15.00),
    "claude-3-haiku": ModelPrice(0.25, 1.25),
    "claude-3-sonnet": ModelPrice(3.00, 15.00),
    "claude-3-opus": ModelPrice(15.00, 75.00),
}

DEFAULT_PRICE = ModelPrice(2.00, 6.00)


def resolve_price(model: str | None) -> ModelPrice:
    """Longest-prefix match so versioned model names resolve to their family."""
    name = (model or "").strip().lower()
    if not name:
        return DEFAULT_PRICE
    if name in PRICES:
        return PRICES[name]
    matches = [key for key in PRICES if name.startswith(key)]
    if matches:
        return PRICES[max(matches, key=len)]
    return DEFAULT_PRICE


def cost_usd(model: str | None, prompt_tokens: int | None, completion_tokens: int | None) -> float:
    """Exact cost from a real usage split."""
    price = resolve_price(model)
    return round(
        (prompt_tokens or 0) / 1_000_000 * price.input_per_1m
        + (completion_tokens or 0) / 1_000_000 * price.output_per_1m,
        6,
    )


def blended_cost_usd(total_tokens: int, model: str | None) -> float:
    """Approximate cost when only a total token count is known."""
    return round(total_tokens / 1000 * resolve_price(model).blended_per_1k, 6)
