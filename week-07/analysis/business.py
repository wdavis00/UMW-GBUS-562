"""Business-cost arithmetic. Every input is supplied later, with its source; none is assumed here.

Each function refuses a number without a source, so a figure in a later report can always be traced.
Categories that do not apply are simply left out (None).
"""

from dataclasses import dataclass
from decimal import Decimal


class AssumptionError(ValueError):
    pass


def _amount(value, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise AssumptionError(f"{name}: give a number as a string, integer or Decimal")
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise AssumptionError(f"{name}: must be a non-negative number")
    return amount


def _sourced(value, source, name: str) -> Decimal | None:
    if value is None:
        return None
    if not isinstance(source, str) or not source.strip():
        raise AssumptionError(f"{name}: a source is required for every assumed value")
    return _amount(value, name)


@dataclass(frozen=True)
class FailureCost:
    """One failure type: its observed rate and what each occurrence costs."""
    failure_type: str
    observed: int                         # occurrences actually observed
    sessions_observed: int                # sessions in which it could have occurred
    consequence_cost: Decimal | None      # direct cost of one occurrence
    handling_hours: Decimal | None        # human handling or rework per occurrence
    labor_rate: Decimal | None            # cost per hour of that handling

    @property
    def rate(self) -> Decimal:
        return Decimal(self.observed) / Decimal(self.sessions_observed)

    @property
    def cost_per_occurrence(self) -> Decimal:
        handling = (self.handling_hours * self.labor_rate
                    if self.handling_hours is not None and self.labor_rate is not None else Decimal(0))
        return (self.consequence_cost or Decimal(0)) + handling

    @property
    def expected_cost_per_session(self) -> Decimal:
        return self.rate * self.cost_per_occurrence


def failure_cost(failure_type: str, observed: int, sessions_observed: int, *,
                 consequence_cost=None, consequence_source=None,
                 handling_hours=None, handling_source=None,
                 labor_rate=None, labor_rate_source=None) -> FailureCost:
    if isinstance(observed, bool) or not isinstance(observed, int) or observed < 0:
        raise AssumptionError("observed must be a non-negative integer count")
    if isinstance(sessions_observed, bool) or not isinstance(sessions_observed, int) or sessions_observed <= 0:
        raise AssumptionError("sessions_observed must be a positive integer count")
    if observed > sessions_observed:
        raise AssumptionError("observed cannot exceed sessions_observed")
    hours = _sourced(handling_hours, handling_source, "handling_hours")
    rate = _sourced(labor_rate, labor_rate_source, "labor_rate")
    if (hours is None) != (rate is None):
        raise AssumptionError("handling_hours and labor_rate must be given together")
    return FailureCost(failure_type, observed, sessions_observed,
                       _sourced(consequence_cost, consequence_source, "consequence_cost"), hours, rate)


def expected_failure_cost(failures: list[FailureCost]) -> Decimal:
    return sum((f.expected_cost_per_session for f in failures), Decimal(0))


@dataclass(frozen=True)
class HumanAlternative:
    labor_type: str
    hourly_rate: Decimal
    rate_source: str
    hours: Decimal
    hours_source: str

    @property
    def cost(self) -> Decimal:
        return self.hourly_rate * self.hours


def human_alternative(labor_type: str, hourly_rate, rate_source: str, hours, hours_source: str) -> HumanAlternative:
    if not isinstance(labor_type, str) or not labor_type.strip():
        raise AssumptionError("labor_type is required")
    return HumanAlternative(labor_type, _sourced(hourly_rate, rate_source, "hourly_rate"), rate_source,
                            _sourced(hours, hours_source, "hours"), hours_source)


def cost_per_successful_outcome(api_cost_per_session, success_rate, *, expected_failure_cost_per_session=None,
                                human_handling_per_session=None) -> Decimal:
    """Expected cost of one successful business outcome.

    The per-session costs that apply are added, then divided by the observed success rate, because
    unsuccessful sessions are paid for too. Categories that do not apply are left as None.
    """
    rate = _amount(success_rate, "success_rate")
    if rate == 0 or rate > 1:
        raise AssumptionError("success_rate must be greater than 0 and at most 1")
    total = _amount(api_cost_per_session, "api_cost_per_session")
    for value, name in ((expected_failure_cost_per_session, "expected_failure_cost_per_session"),
                        (human_handling_per_session, "human_handling_per_session")):
        if value is not None:
            total += _amount(value, name)
    return total / rate


def period_total(cost_per_session, volume, volume_source: str) -> Decimal:
    """Cost over a period, only when a sourced volume is supplied. No default volume exists."""
    return _amount(cost_per_session, "cost_per_session") * _sourced(volume, volume_source, "volume")
