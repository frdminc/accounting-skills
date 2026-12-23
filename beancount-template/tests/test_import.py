"""Importer tests against synthetic fixtures only."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
IMPORTER = REPO / "scripts" / "import_plaid.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def venv_bin(name: str) -> str:
    for base in (REPO / ".venv" / "bin", Path(sys.executable).parent):
        candidate = base / name
        if candidate.exists():
            return str(candidate)
    return shutil.which(name) or name


def init_ledger(tmp: Path) -> Path:
    for name in ("main.beancount", "accounts.beancount", "commodities.beancount", "accounts-map.yaml", "chart.yaml"):
        shutil.copy2(REPO / name, tmp / name)
    for d in ("rules", "prices"):
        shutil.copytree(REPO / d, tmp / d)
    (tmp / "transactions").mkdir()
    (tmp / "transactions" / "2026-sample.beancount").write_text("; empty for import tests\n")
    return tmp


def run_import(ledger: Path, *csv_paths: Path, dry_run: bool = False) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(IMPORTER), "--root", str(ledger)]
    if dry_run:
        cmd.append("--dry-run")
    cmd.extend(str(p) for p in csv_paths)
    import os
    env = {**os.environ, "PATH": str(Path(venv_bin("bean-check")).parent) + os.pathsep + os.environ.get("PATH", "")}
    return subprocess.run(cmd, cwd=ledger, capture_output=True, text=True, env=env)


def bean_check(ledger: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [venv_bin("bean-check"), "--no-cache", str(ledger / "main.beancount")],
        cwd=ledger, capture_output=True, text=True,
    )


def read_txns(ledger: Path, year: int = 2026) -> str:
    path = ledger / "transactions" / f"{year}.beancount"
    return path.read_text() if path.exists() else ""


def block_for(text: str, txn_id: str) -> str:
    blocks = [b for b in text.split("\n\n") if txn_id in b]
    assert blocks, f"{txn_id} not found"
    return blocks[0]


def test_basic_import_pending_rule_year_split(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    result = run_import(ledger, FIXTURES / "sample_plaid.csv")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "pending_skipped=1" in result.stdout
    assert "new=5" in result.stdout  # 6 rows minus 1 pending

    text = read_txns(ledger, 2026)
    text_2025 = read_txns(ledger, 2025)
    assert "fake-txn-001" in text
    assert "Expenses:Personal:Dining" in block_for(text, "fake-txn-001")
    assert "fake-txn-003" not in text  # pending
    assert "PENDING FAKE" not in text
    assert "Expenses:Uncategorized" in block_for(text, "fake-txn-002")
    assert "Expenses:Personal:Subscriptions" in block_for(text, "fake-txn-004")
    assert "Income:Uncategorized" in block_for(text, "fake-txn-005")
    assert "fake-txn-2025" in text_2025
    assert "Assets:ExampleBank:Checking" in text
    assert bean_check(ledger).returncode == 0


def test_dedupe_on_rerun(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    first = run_import(ledger, FIXTURES / "sample_plaid.csv")
    assert first.returncode == 0, first.stdout + first.stderr
    before = read_txns(ledger, 2026)
    second = run_import(ledger, FIXTURES / "sample_plaid.csv")
    assert second.returncode == 0, second.stdout + second.stderr
    assert "new=0" in second.stdout
    assert read_txns(ledger, 2026) == before
    assert bean_check(ledger).returncode == 0


def test_dry_run_does_not_write(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    original = read_txns(ledger, 2026)
    result = run_import(ledger, FIXTURES / "sample_plaid.csv", dry_run=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "fake-txn-001" in result.stdout
    assert read_txns(ledger, 2026) == original


def test_unmapped_file_aborts_without_writing(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    unknown = tmp_path / "unknown-source.csv"
    unknown.write_text(
        "id,date,amount,name\n"
        "fake-unknown-001,2026-03-01,-5.00,UNKNOWN SOURCE ROW\n"
    )
    original = read_txns(ledger, 2026)
    result = run_import(ledger, unknown)
    assert result.returncode != 0
    assert read_txns(ledger, 2026) == original


def test_processor_filename_and_sign_invert(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    result = run_import(
        ledger,
        FIXTURES / "examplepay.csv",
        FIXTURES / "example-card-cashback-0005.csv",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    text = read_txns(ledger)
    # exact filename examplepay.csv -> processor cash balance
    assert "Assets:ExamplePay:Cash" in block_for(text, "fake-pp-cash-out")
    # invert: CSV -60 payment becomes +60 on the liability (owe less)
    assert "Liabilities:ExampleCard:Cashback-0002  60.00 USD" in block_for(text, "fake-cashback-pmt")
    assert bean_check(ledger).returncode == 0


def test_brokerage_handler(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    result = run_import(
        ledger,
        FIXTURES / "example-brokerage-0006.csv",
        FIXTURES / "example-bank-checking-0001.csv",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    text = read_txns(ledger)
    contribution = block_for(text, "fake-vg-contrib")
    assert "fake-vg-cash-in" in contribution
    assert "plaid_id_match:" in contribution
    assert "Assets:ExampleBrokerage:RothIRA:Cash" in contribution
    assert "Income:Personal:Dividends" in block_for(text, "fake-vg-div")
    assert "Assets:ExampleBrokerage:RothIRA:Securities" in block_for(text, "fake-vg-buy")
    assert "{0.00 USD}" not in text
    assert bean_check(ledger).returncode == 0


TRANSFER_FIXTURES = [
    "example-bank-checking-0001.csv",
    "example-bank-savings-0002.csv",
    "example-bank-acme-0003.csv",
    "example-card-rewards-0004.csv",
    "example-brokerage-0006.csv",
]


def test_transfer_matching_and_unmatched_review(tmp_path: Path) -> None:
    ledger = init_ledger(tmp_path)
    fixtures = [FIXTURES / f for f in TRANSFER_FIXTURES]
    result = run_import(ledger, *fixtures)
    assert result.returncode == 0, result.stdout + result.stderr
    # checking-savings, checking-acme, checking-card-rewards, checking-brokerage
    assert "transfers_matched=4" in result.stdout, result.stdout
    text = read_txns(ledger)
    assert "fake-xfer-sav-in" in block_for(text, "fake-xfer-chk-sav")
    assert "fake-xfer-acme-in" in block_for(text, "fake-xfer-chk-acme")
    assert "fake-rewards-pmt" in block_for(text, "fake-epay-rewards")
    assert "Income:AcmeConsulting:Revenue" in block_for(text, "fake-acme-client")
    assert "Expenses:AcmeConsulting:Other:Software" in block_for(text, "fake-acme-saas")
    # orphan card payment parked in clearing by rule; orphan savings transfer for review
    assert "Assets:Transfers:InTransit" in block_for(text, "fake-epay-orphan")
    assert "transfer-review" in block_for(text, "fake-sav-orphan")
    review = (ledger / "reviews" / "unmatched-transfers.txt").read_text()
    assert "fake-sav-orphan" in review
    assert bean_check(ledger).returncode == 0

    # Dedupe must honor both ids on a combined transfer
    again = run_import(ledger, *fixtures)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "new=0" in again.stdout, again.stdout


def test_sample_ledger_dedupe_against_existing_ids(tmp_path: Path) -> None:
    """Ids already in the committed sample file are not imported again."""
    ledger = init_ledger(tmp_path)
    shutil.copy2(REPO / "transactions" / "2026-sample.beancount", ledger / "transactions" / "2026-sample.beancount")
    csv_path = tmp_path / "example-bank-checking-reexport.csv"
    csv_path.write_text(
        "id,account_id,date,amount,direction,currency,name,merchant_name,description,pending,category,account_last4,institution\n"
        "synthetic-0015,synthetic-acct-checking-0001,2026-02-20,-6.50,out,USD,EXAMPLE COFFEE,Example Coffee,COFFEE SHOP,false,{},0001,Example Bank\n"
        "synthetic-0008,synthetic-acct-savings-0002,2026-02-01,200.00,in,USD,FROM CHECKING,Example Bank,FROM CHECKING,false,{},0002,Example Bank\n"
    )
    result = run_import(ledger, csv_path)
    assert result.returncode == 0, result.stdout + result.stderr
    # synthetic-0008 is stored as plaid_id_match on the merged savings transfer
    assert "duplicates=2" in result.stdout, result.stdout
    assert "new=0" in result.stdout
