"""Template tests: ledger validity, dedupe ids, clearing, queries, scripts.

All data in this repository is synthetic.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pytest
from beancount import loader
from beancount.core import data

REPO = Path(__file__).resolve().parent.parent
QUERIES = sorted((REPO / "queries").glob("*.bql"))


def venv_bin(name: str) -> str:
    for base in (REPO / ".venv" / "bin", Path(sys.executable).parent):
        candidate = base / name
        if candidate.exists():
            return str(candidate)
    return shutil.which(name) or name


def bean_check(ledger_dir: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(
        [venv_bin("bean-check"), "--no-cache", str(ledger_dir / "main.beancount")],
        cwd=ledger_dir, capture_output=True, text=True,
    )


def run_query(path: Path) -> subprocess.CompletedProcess:
    with path.open("rb") as fh:
        return subprocess.run(
            [venv_bin("bean-query"), str(REPO / "main.beancount"), "-f", "csv"],
            cwd=REPO, stdin=fh, capture_output=True, text=True,
        )


@pytest.fixture(scope="module")
def entries():
    loaded, errors, _ = loader.load_file(str(REPO / "main.beancount"))
    assert not errors, errors
    return loaded


def test_bean_check_passes() -> None:
    result = bean_check()
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (result.stdout + result.stderr).strip()


def test_plugins_enabled() -> None:
    text = (REPO / "main.beancount").read_text()
    assert 'plugin "beancount.plugins.leafonly"' in text
    assert 'plugin "beancount.plugins.check_commodity"' in text


def test_entities_and_schedule_c_metadata(entries) -> None:
    businesses = set()
    lines = {}
    opened = set()
    for entry in entries:
        if isinstance(entry, data.Open):
            opened.add(entry.account)
            parts = entry.account.split(":")
            if parts[0] in {"Income", "Expenses"} and len(parts) >= 3 and parts[1] not in {"Personal", "Uncategorized"}:
                businesses.add(parts[1])
                lines[entry.account] = (entry.meta or {}).get("schedule_c_line")
    assert {"AcmeConsulting", "NorthsideClub"} <= businesses
    assert "Assets:Transfers:InTransit" in opened
    assert lines["Income:AcmeConsulting:Revenue"] == "L1"
    missing = [a for a, line in lines.items() if not line]
    assert not missing, f"business accounts without schedule_c_line: {missing}"


def test_accounts_file_matches_chart() -> None:
    generated = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "gen-accounts.py"), "--dry-run"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert generated.returncode == 0, generated.stderr
    assert generated.stdout == (REPO / "accounts.beancount").read_text()


def test_no_duplicate_plaid_ids(entries) -> None:
    seen: dict[str, int] = defaultdict(int)
    for entry in entries:
        if not isinstance(entry, data.Transaction):
            continue
        ids = {str(entry.meta[k]) for k in ("plaid_id", "plaid_id_match") if entry.meta.get(k)}
        for value in ids:
            seen[value] += 1
    assert seen, "expected sample transactions with plaid_id metadata"
    dups = {k: n for k, n in seen.items() if n > 1}
    assert not dups, dups


def test_in_transit_clears(entries) -> None:
    balance: dict[str, Decimal] = defaultdict(Decimal)
    touched = False
    for entry in entries:
        if isinstance(entry, data.Transaction):
            for p in entry.postings:
                if p.account == "Assets:Transfers:InTransit" and p.units is not None:
                    touched = True
                    balance[p.units.currency] += p.units.number
    assert touched, "sample should exercise the InTransit clearing account"
    assert all(v == 0 for v in balance.values()), dict(balance)


def test_sample_has_flagged_review_item(entries) -> None:
    flagged = [e for e in entries if isinstance(e, data.Transaction) and e.flag == "!"]
    assert flagged


def test_pay_in_4_liability(entries) -> None:
    balance = Decimal("0")
    for entry in entries:
        if isinstance(entry, data.Transaction):
            for p in entry.postings:
                if p.account == "Liabilities:ExamplePay:PayIn4" and p.units is not None:
                    balance += p.units.number
    # 100.00 purchase less one 25.00 installment.
    assert balance == Decimal("-75.00")


def test_queries_exist() -> None:
    names = {p.name for p in QUERIES}
    assert {
        "business-totals.bql",
        "duplicate-plaid-ids.bql",
        "review-backlog.bql",
        "schedule-c-rollup.bql",
        "transfer-clearing.bql",
    } <= names


@pytest.mark.parametrize("query", QUERIES, ids=lambda p: p.name)
def test_query_runs(query: Path) -> None:
    text = query.read_text()
    first = text.lstrip()[:1]
    # beanquery 0.2.0 silently skips input whose first non-blank character is -, # or ;
    assert first not in {"-", "#", ";"}, f"{query.name} starts with a comment marker"
    result = run_query(query)
    assert result.returncode == 0, result.stdout + result.stderr
    rows = [line for line in result.stdout.splitlines() if line.strip()]
    assert rows, f"{query.name} produced no output"
    if query.name == "duplicate-plaid-ids.bql":
        assert len(rows) == 1, f"duplicate plaid ids reported: {rows[1:]}"
    else:
        assert len(rows) > 1, f"{query.name} returned only a header"


def test_validate_script() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "validate.py"), "--strict-clearing"],
        cwd=REPO, capture_output=True, text=True,
        env={**os.environ, "PATH": str(Path(venv_bin("bean-check")).parent) + os.pathsep + os.environ.get("PATH", "")},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "bean-check: OK" in result.stdout
    assert "duplicate plaid ids: none" in result.stdout


def test_business_totals_script() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "business_totals.py"), "--year", "2026"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "Business: AcmeConsulting" in result.stdout
    assert "Business: NorthsideClub" in result.stdout
    assert re.search(r"L1 Gross receipts\s+1500\.00 USD", result.stdout)
