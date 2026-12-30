"""Tests for date-scoped rules, fixed splits and confidence metadata."""

from __future__ import annotations

import importlib.util
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
IMPORTER = REPO / "scripts" / "import_plaid.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


importer = load_module("template_import_plaid", IMPORTER)
helpers = load_module("template_import_helpers", Path(__file__).with_name("test_import.py"))

HEADER = "id,account_id,date,amount,direction,currency,name,merchant_name,description,pending,category,account_last4,institution\n"


@pytest.fixture
def imported(tmp_path: Path):
    ledger = helpers.init_ledger(tmp_path)
    rows = [
        ("old-last", "2026-12-31", "-30.00", "EXAMPLE DEV TOOL"),
        ("new-first", "2027-01-01", "-30.00", "EXAMPLE DEV TOOL"),
        ("ai", "2027-01-02", "-31.00", "EXAMPLE AI ASSISTANT"),
        ("split-above", "2027-01-03", "-35.00", "EXAMPLE CLOUD STORAGE"),
        ("split-exact", "2027-01-04", "-10.00", "EXAMPLE CLOUD STORAGE"),
        ("split-below", "2027-01-05", "-4.00", "EXAMPLE CLOUD STORAGE"),
        ("mixed", "2027-01-06", "-12.00", "EXAMPLE MEMBERSHIP BUNDLE"),
        ("coffee", "2020-01-02", "-3.00", "EXAMPLE COFFEE"),
    ]
    lines = [HEADER]
    for rid, d, amount, name in rows:
        lines.append(f"fake-{rid}, ,{d},{amount},out,USD,{name},{name},{name},false,{{}},0001,Example Bank\n")
    path = tmp_path / "rules-test.csv"
    path.write_text("".join(lines))
    result = helpers.run_import(ledger, path)
    assert result.returncode == 0, result.stdout + result.stderr
    text = "\n\n".join(p.read_text() for p in sorted((ledger / "transactions").glob("*.beancount")))

    def block(rid: str) -> str:
        found = [b for b in text.split("\n\n") if f'plaid_id: "fake-{rid}"' in b]
        assert len(found) == 1, (rid, text)
        return found[0]

    return ledger, block


def postings(block: str):
    out = []
    for line in block.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] == "USD":
            out.append((parts[0], parts[1]))
    return out


def test_inclusive_date_bounds_and_unbounded_rules(imported):
    ledger, block = imported
    assert "Expenses:Personal:Subscriptions" in block("old-last")
    new = block("new-first")
    assert "Expenses:AcmeConsulting:Other:Software" in new
    assert 'business_confidence: "high"' in new
    assert 'payment_source: "personal-card"' in new
    assert 'review: "reimburse-or-owner-contrib"' in new
    assert "Expenses:Personal:Dining" in block("coffee")
    assert 'review: "verify-business-pct"' in block("ai")
    assert 'business_confidence: "medium"' in block("ai")
    assert 'business_confidence: "mixed"' in block("mixed")
    assert 'review: "split-personal-business"' in block("mixed")
    check = helpers.bean_check(ledger)
    assert check.returncode == 0, check.stdout + check.stderr


def test_fixed_split_above_at_and_below(imported):
    _, block = imported
    assert postings(block("split-above")) == [
        ("Assets:ExampleBank:Checking", "-35.00"),
        ("Expenses:Personal:Subscriptions", "10.00"),
        ("Expenses:AcmeConsulting:Other:Software", "25.00"),
    ]
    assert 'business_confidence: "high"' in block("split-above")
    for rid, amount in (("split-exact", "10.00"), ("split-below", "4.00")):
        b = block(rid)
        assert postings(b) == [
            ("Assets:ExampleBank:Checking", "-" + amount),
            ("Expenses:Personal:Subscriptions", amount),
        ]
        assert 'business_confidence: "low"' in b
        assert "review:" not in b


def write_rule(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "rules.yaml"
    path.write_text("rules:\n  - match: 'X'\n    account: Expenses:Personal:Misc\n" + body)
    return path


def test_parse_quoted_unquoted_and_missing_dates(tmp_path: Path):
    rules = importer.load_rules(write_rule(tmp_path, '    min_date: 2027-01-01\n    max_date: "2027-01-31"\n'))
    assert rules[0].min_date == date(2027, 1, 1)
    assert rules[0].max_date == date(2027, 1, 31)
    unbounded = importer.load_rules(write_rule(tmp_path, ""))
    assert unbounded[0].min_date is None and unbounded[0].max_date is None
    assert unbounded[0].split_account is None


def test_upper_bound_is_inclusive(tmp_path: Path):
    from types import SimpleNamespace

    rule = importer.load_rules(write_rule(tmp_path, '    min_date: "2027-01-01"\n    max_date: "2027-01-31"\n'))

    def match(d):
        txn = SimpleNamespace(date=d, source_account="Assets:ExampleBank:Checking",
                              amount=Decimal("-1.00"), merchant="X", name="X")
        return importer.match_rule(rule, txn)

    assert match(date(2026, 12, 31)) is None
    assert match(date(2027, 1, 1)) is not None
    assert match(date(2027, 1, 31)) is not None
    assert match(date(2027, 2, 1)) is None


def test_split_refund_reverses_allocation(tmp_path: Path):
    from types import SimpleNamespace

    rule = importer.load_rules(write_rule(
        tmp_path, '    split_account: Expenses:Personal:Subscriptions\n    split_fixed_usd: "10.00"\n'))[0]
    txn = SimpleNamespace(amount=Decimal("15.00"), currency="USD",
                          source_account="Assets:ExampleBank:Checking", path=tmp_path, plaid_id="fake")
    result, _ = importer.rule_split_postings(rule, txn)
    assert [p[1] for p in result] == [Decimal("15.00"), Decimal("-10.00"), Decimal("-5.00")]


@pytest.mark.parametrize("body", [
    "    min_date: 'not-a-date'\n",
    '    min_date: "2027-02-01"\n    max_date: "2027-01-01"\n',
    "    split_account: Expenses:Personal:Subscriptions\n",
    '    split_fixed_usd: "10.00"\n',
    '    split_account: Expenses:Personal:Subscriptions\n    split_fixed_usd: "0"\n',
    '    split_account: Expenses:Personal:Subscriptions\n    split_fixed_usd: "NaN"\n',
])
def test_invalid_rules_rejected(tmp_path: Path, body: str):
    with pytest.raises(SystemExit):
        importer.load_rules(write_rule(tmp_path, body))
