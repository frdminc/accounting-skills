"""Synthetic tests for owner-transfer matching, manual review, and account dates."""
from __future__ import annotations

import csv
import importlib.util
import shutil
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


helpers = load("owner_transfer_helpers", Path(__file__).with_name("test_import.py"))


def setup(tmp_path):
    ledger = helpers.init_ledger(tmp_path)
    shutil.copy2(REPO / "rules/categorization-rules.example.yaml", ledger / "rules/rules.yaml")
    # Exercise rule categorization when the two sides are not auto-merged.
    transfers = ledger / "rules/transfers.yaml"
    config = yaml.safe_load(transfers.read_text())
    config["pairs"] = []
    transfers.write_text(yaml.safe_dump(config))
    return ledger


def run(ledger, name, rows):
    path = ledger / f"{name}.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "amount", "name", "description", "pending", "account_last4", "institution"])
        for rid, day, amount, text, description, last4 in rows:
            w.writerow([rid, day, amount, text, description, "false", last4, "Example Bank"])
    result = helpers.run_import(ledger, path)
    assert result.returncode == 0, result.stdout + result.stderr
    return "\n\n".join(p.read_text() for p in sorted((ledger / "transactions").glob("*.beancount")))


def block(text, rid):
    import re
    found = [b for b in re.split(r"(?m)^(?=\d{4}-\d{2}-\d{2} )", text) if f'plaid_id: "{rid}"' in b]
    assert len(found) == 1, (rid, text)
    return found[0]


def test_owner_transfer_requires_name_or_unique_outflow(tmp_path):
    ledger = setup(tmp_path)
    text = run(ledger, "first", [
        ("out", "2027-01-04", "-10.00", "EXAMPLE PEER TO BUSINESS", "", "0001"),
        ("matched", "2027-01-05", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
        ("named", "2027-02-01", "10.00", "EXAMPLE PEER CREDIT", "From Example Owner", "0003"),
        ("unknown", "2027-03-01", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
        ("payout", "2027-03-02", "19.00", "EXAMPLE PROCESSOR PAYOUT", "", "0003"),
    ])
    assert "Equity:AcmeConsulting:OwnerContributions" in block(text, "matched")
    assert 'owner_transfer_match: "out"' in block(text, "matched")
    assert "Equity:AcmeConsulting:OwnerContributions" in block(text, "named")
    assert "Income:Uncategorized" in block(text, "unknown")
    assert "#manual-review" in block(text, "unknown")
    assert "Assets:Transfers:InTransit" in block(text, "payout")

    text = run(ledger, "second", [
        ("reused", "2027-01-06", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
        ("out2", "2027-04-01", "-10.00", "EXAMPLE PEER TO BUSINESS", "", "0001"),
    ])
    assert "#manual-review" in block(text, "reused")
    text = run(ledger, "third", [
        ("later", "2027-04-02", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
    ])
    assert "Equity:AcmeConsulting:OwnerContributions" in block(text, "later")
    check = helpers.bean_check(ledger)
    assert check.returncode == 0, check.stdout + check.stderr


def test_ambiguous_deposits_go_to_manual_review(tmp_path):
    ledger = setup(tmp_path)
    text = run(ledger, "ambiguous", [
        ("out", "2027-01-04", "-10.00", "EXAMPLE PEER TO BUSINESS", "", "0001"),
        ("a", "2027-01-05", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
        ("b", "2027-01-06", "10.00", "EXAMPLE PEER CREDIT", "", "0003"),
    ])
    assert "#manual-review" in block(text, "a")
    assert "#manual-review" in block(text, "b")


def test_generator_supports_asset_open_date_and_comments():
    gen = load("owner_transfer_gen", REPO / "scripts/gen-accounts.py")
    chart = yaml.safe_load((REPO / "chart.yaml").read_text())
    chart["assets"].append({
        "account": "Assets:ExamplePay:Second",
        "open_date": "2026-06-01",
        "comments": ["Balance unconfirmed until statements are pulled."],
    })
    output = gen.generate(chart)
    assert "; Balance unconfirmed until statements are pulled.\n2026-06-01 open Assets:ExamplePay:Second USD" in output
