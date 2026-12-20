#!/usr/bin/env python3
"""
India New vs Old Tax Regime Comparator
Compares income tax under India's new and old regimes with common deductions (80C, 80D, HRA, standard deduction) and finds the break-even deduction level.

Author: Shabd Vyas — AI Engineer
Website: https://shabdvyas.in
LinkedIn: https://www.linkedin.com/in/shabdvyas

Stdlib only. Run `python3 india_new_vs_old_tax_regime_comparator.py` for a non-interactive demo.
Note: educational estimate with illustrative slabs, not tax advice.
"""
from __future__ import annotations

import argparse
import math
import statistics
from dataclasses import dataclass, field
from typing import Iterable, Sequence


# ---------------------------------------------------------------------------
# Small shared helpers (kept dependency-free on purpose)
# ---------------------------------------------------------------------------

def clamp(value: float, low: float, high: float) -> float:
    """Return *value* limited to the inclusive [low, high] range."""
    return max(low, min(high, value))


def pct(part: float, whole: float) -> float:
    """Percentage of *part* in *whole*; 0.0 when whole is zero."""
    return 0.0 if whole == 0 else 100.0 * part / whole


def inr(amount: float) -> str:
    """Format an amount in Indian style, e.g. Rs 12,34,567."""
    sign = "-" if amount < 0 else ""
    whole = int(round(abs(amount)))
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return f"{sign}Rs {s}"


def num(value: float, digits: int = 1) -> str:
    """Compact number formatting without trailing noise."""
    return f"{value:,.{digits}f}"


def bar(label: str, value: float, maximum: float, width: int = 28) -> str:
    """One ASCII bar row, scaled against *maximum*."""
    filled = 0 if maximum <= 0 else int(round(width * clamp(value / maximum, 0, 1)))
    return f"  {label:<26} {'#' * filled}{'.' * (width - filled)} {num(value)}"


def score_band(score: float) -> str:
    """Human label for a 0-100 score."""
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 55:
        return "Fair - room to improve"
    if score >= 40:
        return "Needs attention"
    return "Action needed"


def mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    return statistics.median(values) if values else 0.0


@dataclass
class Report:
    """Structured result returned by analyze()."""

    title: str
    rows: list[tuple[str, str]] = field(default_factory=list)
    chart: list[tuple[str, float]] = field(default_factory=list)
    score: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def render(self) -> str:
        lines = ["=" * 68, self.title, "=" * 68]
        for key, value in self.rows:
            lines.append(f"  {key:<34} {value}")
        if self.chart:
            lines.append("-" * 68)
            top = max(v for _, v in self.chart) or 1.0
            lines.extend(bar(k, v, top) for k, v in self.chart)
        lines.append("-" * 68)
        lines.append(f"  Overall score: {self.score:.0f}/100  ({score_band(self.score)})")
        if self.recommendations:
            lines.append("  Recommendations:")
            lines.extend(f"   - {r}" for r in self.recommendations)
        return "\n".join(lines)


def validate_positive(**values: float) -> None:
    """Raise ValueError naming the first non-positive input."""
    for name, value in values.items():
        if value is None or (isinstance(value, (int, float)) and value < 0):
            raise ValueError(f"{name} must not be negative, got {value!r}")


NEW_SLABS = [(400000, 0), (800000, 5), (1200000, 10), (1600000, 15),
             (2000000, 20), (2400000, 25), (float("inf"), 30)]
OLD_SLABS = [(250000, 0), (500000, 5), (1000000, 20), (float("inf"), 30)]


def slab_tax(taxable: float, slabs) -> float:
    tax, prev = 0.0, 0.0
    for limit, rate in slabs:
        if taxable <= prev:
            break
        tax += (min(taxable, limit) - prev) * rate / 100
        prev = limit
    return tax * 1.04  # 4% health & education cess


def analyze(gross_salary: float = 1800000, deduction_80c: float = 150000,
            deduction_80d: float = 25000, hra_exemption: float = 240000,
            home_loan_interest: float = 0) -> Report:
    """Compare regimes for a salaried taxpayer (illustrative slabs)."""
    validate_positive(gross_salary=gross_salary)
    new_taxable = max(0.0, gross_salary - 75000)   # standard deduction (new)
    deductions = (min(deduction_80c, 150000) + deduction_80d + hra_exemption
                  + min(home_loan_interest, 200000))
    old_taxable = max(0.0, gross_salary - 50000 - deductions)
    new_tax = slab_tax(new_taxable, NEW_SLABS)
    old_tax = slab_tax(old_taxable, OLD_SLABS)
    if new_taxable <= 1275000:
        new_tax = 0.0  # rebate zone (illustrative)
    better = "New regime" if new_tax <= old_tax else "Old regime"
    saving = abs(new_tax - old_tax)
    # Break-even: extra deductions old regime would need to match new tax.
    lo, hi = 0.0, gross_salary
    for _ in range(50):
        mid = (lo + hi) / 2
        if slab_tax(max(0.0, gross_salary - 50000 - mid), OLD_SLABS) > new_tax:
            lo = mid
        else:
            hi = mid
    rows = [("Gross salary", inr(gross_salary)),
            ("New regime taxable", inr(new_taxable)),
            ("New regime tax (incl. cess)", inr(new_tax)),
            ("Old regime deductions", inr(deductions)),
            ("Old regime taxable", inr(old_taxable)),
            ("Old regime tax (incl. cess)", inr(old_tax)),
            ("Better option", f"{better} (saves {inr(saving)})"),
            ("Old regime break-even deductions", inr(hi)),
            ("Effective rate (better)", f"{pct(min(new_tax, old_tax), gross_salary):.2f}%")]
    chart = [("New regime tax", new_tax), ("Old regime tax", old_tax)]
    score = clamp(100 - pct(min(new_tax, old_tax), gross_salary) * 4, 0, 100)
    recs = [f"Choose the {better.lower()} based on your actual deductions.",
            "Salaried taxpayers can switch regimes each year when filing.",
            "Slabs/rebates change in Budgets - verify for the current FY."]
    return Report("New vs old tax regime", rows, chart, score, recs)


def demo_reports() -> list[Report]:
    return [analyze(),
            analyze(gross_salary=1200000, hra_exemption=0, deduction_80c=50000),
            analyze(gross_salary=3000000, hra_exemption=600000,
                    home_loan_interest=200000, deduction_80d=50000)]

def demo() -> None:
    """Run built-in example scenarios (no keyboard input needed)."""
    print("India New vs Old Tax Regime Comparator - demo scenarios\n")
    for report in demo_reports():
        print(report.render())
        print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compares income tax under India's new and old regimes with common deductions (80C, 80D, HRA, standard deduction) and finds the break-even deduction level.")
    parser.add_argument("--demo", action="store_true",
                        help="run the built-in demo (this is also the default)")
    parser.parse_args()
    demo()


if __name__ == "__main__":
    main()
