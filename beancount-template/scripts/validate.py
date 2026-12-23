#!/usr/bin/env python3
"""Validate and sanity-check the ledger (read-only).

Checks:
  1. bean-check --no-cache passes with zero errors.
  2. No plaid_id (or plaid_id_match) appears on more than one transaction.
  3. Assets:Transfers:InTransit balance, reported per currency. Nonzero is an
     open item to explain, not automatically an error (use --strict-clearing
     to fail on it).
  4. Review backlog: postings to Uncategorized accounts, transactions with
     review: metadata, #transfer-review tags, and ! flagged entries.

Exit code 0 when checks pass, 1 otherwise.

    python scripts/validate.py
    python scripts/validate.py --strict-clearing
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from beancount import loader
from beancount.core import data

ROOT = Path(__file__).resolve().parent.parent


def find_bean_check(root: Path) -> str:
    for p in (root / ".venv" / "bin" / "bean-check", ROOT / ".venv" / "bin" / "bean-check"):
        if p.exists():
            return str(p)
    return shutil.which("bean-check") or "bean-check"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--ledger", type=Path, default=None)
    parser.add_argument("--strict-clearing", action="store_true", help="Fail if InTransit is nonzero")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    ledger = args.ledger or (root / "main.beancount")
    problems = 0

    proc = subprocess.run(
        [find_bean_check(root), "--no-cache", str(ledger)],
        cwd=root, capture_output=True, text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 0:
        print("bean-check: OK")
    else:
        problems += 1
        print("bean-check: FAILED")
        sys.stdout.write(output)

    entries, errors, _ = loader.load_file(str(ledger))
    if errors and proc.returncode == 0:
        problems += 1
        print(f"loader: {len(errors)} error(s)")

    id_txns: dict[str, int] = defaultdict(int)
    clearing: dict[str, Decimal] = defaultdict(Decimal)
    uncategorized = review = transfer_review = flagged = 0
    for entry in entries:
        if not isinstance(entry, data.Transaction):
            continue
        ids = set()
        for key in ("plaid_id", "plaid_id_match"):
            value = (entry.meta or {}).get(key)
            if value:
                ids.add(str(value))
        for value in ids:
            id_txns[value] += 1
        if entry.flag == "!":
            flagged += 1
        if "transfer-review" in (entry.tags or set()):
            transfer_review += 1
        if (entry.meta or {}).get("review") is not None or any(
            (p.meta or {}).get("review") is not None for p in entry.postings
        ):
            review += 1
        for p in entry.postings:
            if "Uncategorized" in p.account:
                uncategorized += 1
            if p.account == "Assets:Transfers:InTransit" and p.units is not None:
                clearing[p.units.currency] += p.units.number

    dups = sorted(k for k, n in id_txns.items() if n > 1)
    if dups:
        problems += 1
        print(f"duplicate plaid ids: {len(dups)}")
        for d in dups:
            print(f"  {d} on {id_txns[d]} transactions")
    else:
        print(f"duplicate plaid ids: none ({len(id_txns)} ids checked)")

    nonzero = {c: n for c, n in clearing.items() if n != 0}
    if nonzero:
        for c, n in sorted(nonzero.items()):
            print(f"Assets:Transfers:InTransit: {n.quantize(Decimal('0.01'))} {c} (open item)")
        if args.strict_clearing:
            problems += 1
    else:
        print("Assets:Transfers:InTransit: 0.00 (clear)")

    print(
        f"review backlog: uncategorized_postings={uncategorized} review_metadata={review} "
        f"transfer_review={transfer_review} flagged={flagged}"
    )
    print("result: " + ("OK" if problems == 0 else f"{problems} problem(s)"))
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
