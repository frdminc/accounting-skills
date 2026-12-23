#!/usr/bin/env python3
"""Per-business income and expense totals rolled up by schedule_c_line.

bean-query cannot reliably read Open metadata in every version, so this
script uses the Beancount loader and groups postings by the Open
directive's schedule_c_line metadata.

    just totals                 # year 2026
    just totals year=2025
    .venv/bin/python scripts/business_totals.py --year 2026
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from beancount import loader
from beancount.core import data

ROOT = Path(__file__).resolve().parent.parent

# Display order and labels for Schedule C lines.
LINE_ORDER = [
    "L1",
    "L8",
    "L9",
    "L10",
    "L11",
    "L13",
    "L15",
    "L16",
    "L17",
    "L18",
    "L20",
    "L21",
    "L22",
    "L23",
    "L24a",
    "L24b",
    "L25",
    "L26",
    "L27a",
]

LINE_LABELS = {
    "L1": "L1 Gross receipts",
    "L8": "L8 Advertising",
    "L9": "L9 Car",
    "L10": "L10 Commissions",
    "L11": "L11 Contract labor",
    "L13": "L13 Depreciation",
    "L15": "L15 Insurance",
    "L16": "L16 Interest",
    "L17": "L17 Legal/professional",
    "L18": "L18 Office",
    "L20": "L20 Rent",
    "L21": "L21 Repairs",
    "L22": "L22 Supplies",
    "L23": "L23 Taxes/licenses",
    "L24a": "L24a Travel",
    "L24b": "L24b Meals",
    "L25": "L25 Utilities",
    "L26": "L26 Wages",
    "L27a": "L27a Other",
}


def business_from_account(account: str) -> str | None:
    parts = account.split(":")
    if len(parts) >= 3 and parts[0] in {"Income", "Expenses"}:
        if parts[1] in {"Personal", "Uncategorized"}:
            return None
        return parts[1]
    return None


def money(number: Decimal, currency: str) -> str:
    return f"{number.quantize(Decimal('0.01')):>12} {currency}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--ledger", type=Path, default=None)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    ledger = args.ledger or (root / "main.beancount")
    entries, errors, _options = loader.load_file(str(ledger))
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1

    open_line: dict[str, str] = {}
    currency_of: dict[str, str] = {}
    businesses: list[str] = []
    seen_biz: set[str] = set()
    for entry in entries:
        if isinstance(entry, data.Open):
            line = (entry.meta or {}).get("schedule_c_line")
            if line is not None:
                open_line[entry.account] = str(line)
            if entry.currencies:
                currency_of[entry.account] = entry.currencies[0]
            biz = business_from_account(entry.account)
            if biz and biz not in seen_biz:
                seen_biz.add(biz)
                businesses.append(biz)

    # totals[business]['income'|'expense'][line][currency] = Decimal
    totals: dict[str, dict[str, dict[str, dict[str, Decimal]]]] = defaultdict(
        lambda: {"income": defaultdict(lambda: defaultdict(Decimal)),
                 "expense": defaultdict(lambda: defaultdict(Decimal))}
    )

    for entry in entries:
        if not isinstance(entry, data.Transaction):
            continue
        if entry.date.year != args.year:
            continue
        for posting in entry.postings:
            biz = business_from_account(posting.account)
            if not biz or posting.units is None:
                continue
            line = open_line.get(posting.account, "unmapped")
            currency = posting.units.currency or currency_of.get(posting.account, "USD")
            number = posting.units.number
            if posting.account.startswith("Income:"):
                # Income is credit-normal in Beancount (negative postings).
                totals[biz]["income"][line][currency] += -number
            elif posting.account.startswith("Expenses:"):
                totals[biz]["expense"][line][currency] += number

    if not businesses:
        print("no businesses found in the ledger", file=sys.stderr)
        return 1

    for biz in businesses:
        print(f"Business: {biz}    Year: {args.year}")
        income = totals[biz]["income"]
        expense = totals[biz]["expense"]
        currencies = sorted(
            {c for by_ccy in list(income.values()) + list(expense.values()) for c in by_ccy}
            or {"USD"}
        )

        print("  Income")
        income_totals = defaultdict(Decimal)
        income_lines = sorted(income, key=lambda ln: (LINE_ORDER.index(ln) if ln in LINE_ORDER else 99, ln))
        if not income_lines:
            income_lines = ["L1"]
        for line in income_lines:
            label = LINE_LABELS.get(line, line)
            for ccy in currencies:
                amt = income[line][ccy]
                income_totals[ccy] += amt
                print(f"    {label:<28} {money(amt, ccy)}")
        for ccy in currencies:
            print(f"    {'Total income':<28} {money(income_totals[ccy], ccy)}")

        print("  Expenses")
        expense_totals = defaultdict(Decimal)
        # Show every Schedule C expense line so the skeleton is useful even at zero.
        expense_lines = [ln for ln in LINE_ORDER if ln != "L1"]
        extra = [ln for ln in expense if ln not in expense_lines]
        for line in expense_lines + extra:
            label = LINE_LABELS.get(line, line)
            for ccy in currencies:
                amt = expense[line][ccy]
                expense_totals[ccy] += amt
                print(f"    {label:<28} {money(amt, ccy)}")
        for ccy in currencies:
            print(f"    {'Total expenses':<28} {money(expense_totals[ccy], ccy)}")
            net = income_totals[ccy] - expense_totals[ccy]
            print(f"    {'Net':<28} {money(net, ccy)}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
