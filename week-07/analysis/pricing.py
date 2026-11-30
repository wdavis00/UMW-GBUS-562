"""External, verified model prices. Nothing here is a price.

The price file is filled in only from a current authoritative source, with the source and the date
checked recorded for every model. A model with no entry has no cost: it is reported as missing,
never as zero.
"""

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

SCHEMA = "week07-prices/1"
UNIT_TOKENS = {"per_million_tokens": Decimal(1_000_000), "per_thousand_tokens": Decimal(1_000)}


class PriceError(ValueError):
    pass


@dataclass(frozen=True)
class Price:
    model: str
    input_price: Decimal
    output_price: Decimal
    unit: str
    currency: str
    source: str
    checked: str

    def call_cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        per = UNIT_TOKENS[self.unit]
        return (Decimal(input_tokens) * self.input_price + Decimal(output_tokens) * self.output_price) / per


def _money(value, where: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise PriceError(f"{where}: give the price as a string or integer, for example \"3.00\"")
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise PriceError(f"{where}: not a number") from None
    if not amount.is_finite() or amount < 0:
        raise PriceError(f"{where}: must be a non-negative number")
    return amount


class PriceTable:
    def __init__(self, prices: dict[str, Price], synthetic: bool):
        self.prices = prices
        self.synthetic = synthetic

    def lookup(self, model: str) -> Price | None:
        return self.prices.get(model)

    @property
    def models(self) -> list[str]:
        return sorted(self.prices)


def load_prices(path) -> PriceTable:
    data = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=str)
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise PriceError(f"price file must declare schema {SCHEMA}")
    unit, currency = data.get("unit"), data.get("currency")
    if unit not in UNIT_TOKENS:
        raise PriceError(f"unit must be one of {sorted(UNIT_TOKENS)}")
    if not isinstance(currency, str) or not currency:
        raise PriceError("currency is required")
    entries = data.get("prices")
    if not isinstance(entries, list):
        raise PriceError("prices must be a list")
    prices = {}
    for index, entry in enumerate(entries):
        where = f"prices[{index}]"
        if not isinstance(entry, dict):
            raise PriceError(f"{where}: not an object")
        model = entry.get("model")
        if not isinstance(model, str) or not model:
            raise PriceError(f"{where}: model is required")
        if model in prices:
            raise PriceError(f"{where}: {model} is listed twice")
        for name in ("source", "checked"):
            if not isinstance(entry.get(name), str) or not entry[name].strip():
                raise PriceError(f"{where}: {name} is required for every price")
        prices[model] = Price(model, _money(entry.get("input"), f"{where}.input"),
                              _money(entry.get("output"), f"{where}.output"), unit, currency,
                              entry["source"], entry["checked"])
    return PriceTable(prices, synthetic=bool(data.get("synthetic", False)))
