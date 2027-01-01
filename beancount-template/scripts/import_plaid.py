#!/usr/bin/env python3
"""Import Finance/Plaid transaction CSVs into transactions/<year>.beancount.

Default input directory: imports/plaid/, scanned recursively (dated
subdirectories such as imports/plaid/2026-11-16/ are included).

After a successful write, bean-check is run on main.beancount. On
failure the year files are rolled back and this script exits non-zero.

See the README for CSV column assumptions, sign conventions, the
brokerage portfolio handler, and transfer matching.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

ID_COLUMNS = ("id", "transaction_id", "txn_id", "plaid_id", "transactionid")
DATE_COLUMNS = (
    "date",
    "transaction_date",
    "booked_date",
    "booking_date",
    "authorized_date",
    "posted_date",
    "post_date",
    "trans_date",
)
AMOUNT_COLUMNS = ("amount", "transaction_amount", "amt", "value")
NAME_COLUMNS = (
    "name",
    "description",
    "original_description",
    "original_name",
    "memo",
    "details",
)
MERCHANT_COLUMNS = (
    "merchant_name",
    "merchant",
    "merchant_entity",
    "payee",
    "counterparty",
)
PENDING_COLUMNS = ("pending", "is_pending", "pending_transaction", "ispending")
ACCOUNT_ID_COLUMNS = (
    "account_id",
    "liability_id",
    "portfolio_id",
    "plaid_account_id",
    "accountid",
    "account_identifier",
)
LAST4_COLUMNS = (
    "account_last4",
    "last4",
    "mask",
    "account_mask",
    "account_number_last4",
    "account_number",
)
INSTITUTION_COLUMNS = (
    "institution",
    "institution_name",
    "bank",
    "bank_name",
    "institution_id",
)
ACCOUNT_NAME_COLUMNS = (
    "account_name",
    "official_name",
    "account",
    "account_official_name",
    "product",
)
CURRENCY_COLUMNS = ("iso_currency_code", "currency", "currency_code", "iso_currency")
DIRECTION_COLUMNS = ("direction", "txn_direction", "amount_direction")
CATEGORY_COLUMNS = ("category", "personal_finance_category", "pfc")
TYPE_COLUMNS = ("type", "transaction_type", "investment_transaction_type")
TICKER_COLUMNS = ("ticker_symbol", "ticker", "symbol")
SECURITY_COLUMNS = ("security_name", "security", "name")  # name only as fallback in handler
PRICE_COLUMNS = ("price", "unit_price")
QUANTITY_COLUMNS = ("quantity", "qty", "shares", "units")
FEES_COLUMNS = ("fees", "fee")

PENDING_TRUE = {"1", "true", "t", "yes", "y", "pending"}

HEADER = (
    "; Transactions for {year}.\n"
    "; Managed by scripts/import_plaid.py (sorted rewrite on import). "
    "Hand comments may not be preserved.\n"
)


@dataclass
class AccountMapEntry:
    beancount: str
    last4: str | None
    institution: str | None
    aliases: list[str]
    sign: str
    plaid_account_id: str | None
    match_hints: list[str]
    filename_regex: re.Pattern[str] | None
    type: str | None = None
    handler: str | None = None
    cash_account: str | None = None
    securities_account: str | None = None
    dividend_account: str | None = None


@dataclass
class Rule:
    pattern: re.Pattern[str]
    account: str
    source: str | None = None
    source_regex: bool = False
    # Optional exact signed amount (after the per-account sign convention).
    amount: Decimal | None = None
    # Optional sign filter: "in" (amount > 0) or "out" (amount < 0).
    direction: str | None = None
    # Extra metadata written on the transaction (e.g. review: business-guess).
    meta: dict[str, str] = field(default_factory=dict)
    # Clears the #transfer-review tag when this rule matches. Implied when the
    # rule's account is a balance-sheet account (Assets/Liabilities/Equity).
    resolves_transfer: bool = False
    # Optional inclusive date bounds (ISO YYYY-MM-DD). A rule with a bound is
    # skipped for transactions outside [min_date, max_date]. None = unbounded.
    min_date: date | None = None
    max_date: date | None = None
    # Optional fixed split: up to split_fixed_usd goes to split_account; any
    # remainder goes to the rule's main account.
    split_account: str | None = None
    split_fixed_usd: Decimal | None = None
    # Optional replacement metadata when the whole charge goes to split_account.
    split_fixed_only_meta: dict[str, str] | None = None
    owner_transfer: dict | None = None
    owner_matches: dict[str, dict[str, str]] = field(default_factory=dict)
    manual_review: bool = False


@dataclass
class TransferPair:
    id: str
    accounts: tuple[str, str]
    name_regex: dict[str, re.Pattern[str]]


@dataclass
class TransferConfig:
    window_days: int
    pairs: list[TransferPair]
    review_name: re.Pattern[str] | None
    review_category: re.Pattern[str] | None
    liability_name: re.Pattern[str] | None
    liability_category: re.Pattern[str] | None


@dataclass
class RawTxn:
    plaid_id: str
    date: date
    amount: Decimal  # after per-account sign convention
    raw_amount: Decimal
    name: str
    merchant: str
    pending: bool
    source_account: str
    currency: str
    path: Path
    category: str = ""
    direction: str = ""
    vg_type: str = ""
    ticker: str = ""
    security_name: str = ""
    price: Decimal | None = None
    quantity: Decimal | None = None
    fees: Decimal | None = None
    handler: str | None = None
    cash_account: str | None = None
    securities_account: str | None = None
    dividend_account: str | None = None
    owner_details: str = ""


def norm_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", key.strip().lower()).strip("_")


def first_col(row: dict[str, str], names: tuple[str, ...]) -> str | None:
    for name in names:
        if name in row and row[name] not in (None, ""):
            return str(row[name]).strip()
    return None


def parse_bool(value: str | None) -> bool:
    if value is None or value == "":
        return False
    return value.strip().lower() in PENDING_TRUE


def parse_amount(value: str) -> Decimal:
    if value is None:
        raise InvalidOperation("missing amount")
    cleaned = value.strip()
    if cleaned == "":
        raise InvalidOperation("empty amount")
    negative = False
    if cleaned.startswith("(") and cleaned.endswith(")"):
        negative = True
        cleaned = cleaned[1:-1]
    cleaned = cleaned.replace("$", "").replace(",", "").replace("USD", "").strip()
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    amount = Decimal(cleaned)
    if negative:
        amount = -amount
    return amount


def try_parse_amount(value: str | None) -> Decimal | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return parse_amount(str(value))
    except (InvalidOperation, ValueError):
        return None


def parse_date(value: str) -> date:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%Y/%m/%d", "%Y%m%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError as exc:
        raise ValueError(f"unrecognized date: {value!r}") from exc


def last4_from(value: str | None) -> str | None:
    if not value:
        return None
    digits = re.sub(r"\D", "", value)
    if len(digits) >= 4:
        return digits[-4:]
    return None


def parse_category(raw: str | None) -> str:
    if not raw:
        return ""
    text = raw.strip()
    if text.startswith("{") or text.startswith("["):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return text
        if isinstance(data, dict):
            return str(
                data.get("detailed")
                or data.get("primary")
                or data.get("category")
                or text
            )
    return text


def load_account_map(path: Path) -> list[AccountMapEntry]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    entries: list[AccountMapEntry] = []
    for raw in data.get("accounts") or []:
        plaid_id = raw.get("plaid_account_id")
        if plaid_id is not None:
            plaid_id = str(plaid_id).strip() or None
        last4 = raw.get("last4")
        last4 = str(last4).strip() if last4 not in (None, "") else None
        sign = str(raw.get("sign") or "cashflow").strip().lower()
        if sign not in {"cashflow", "invert"}:
            raise SystemExit(f"{path}: unknown sign {sign!r} for {raw.get('beancount')}")
        aliases = [str(a) for a in (raw.get("institution_aliases") or [])]
        hints = [str(h) for h in (raw.get("match_hints") or [])]
        fname_re = raw.get("filename_regex")
        entries.append(
            AccountMapEntry(
                beancount=str(raw["beancount"]),
                last4=last4,
                institution=(str(raw["institution"]) if raw.get("institution") else None),
                aliases=aliases,
                sign=sign,
                plaid_account_id=plaid_id,
                match_hints=hints,
                filename_regex=re.compile(fname_re) if fname_re else None,
                type=(str(raw["type"]) if raw.get("type") else None),
                handler=(str(raw["handler"]) if raw.get("handler") else None),
                cash_account=(str(raw["cash_account"]) if raw.get("cash_account") else None),
                securities_account=(
                    str(raw["securities_account"]) if raw.get("securities_account") else None
                ),
                dividend_account=(
                    str(raw["dividend_account"]) if raw.get("dividend_account") else None
                ),
            )
        )
    return entries


def parse_rule_date(value: object, path: Path, match: object, key: str) -> date | None:
    """Parse an optional rule min_date/max_date (ISO YYYY-MM-DD, inclusive).

    PyYAML loads an unquoted YYYY-MM-DD as datetime.date; quoted values arrive
    as strings. Both are accepted.
    """
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise SystemExit(
            f"{path}: rule {match!r}: {key} must be an ISO date YYYY-MM-DD, got {text!r}"
        )


def parse_rule_split(
    raw: dict, path: Path
) -> tuple[str | None, Decimal | None, dict[str, str] | None]:
    has_account = "split_account" in raw
    has_amount = "split_fixed_usd" in raw
    prefix = f"{path}: rule {raw.get('match')!r}"
    if not has_account and not has_amount:
        if "split_fixed_only_meta" in raw:
            raise SystemExit(f"{prefix}: split_fixed_only_meta requires a split")
        return None, None, None
    if not (has_account and has_amount) or not raw.get("split_account"):
        raise SystemExit(f"{prefix}: split_account and split_fixed_usd must be set together")
    try:
        fixed = Decimal(str(raw["split_fixed_usd"]))
    except InvalidOperation:
        raise SystemExit(f"{prefix}: split_fixed_usd must be a positive USD amount")
    try:
        valid = (
            fixed.is_finite()
            and fixed > 0
            and fixed == fixed.quantize(Decimal("0.01"))
        )
    except InvalidOperation:
        valid = False
    if not valid:
        raise SystemExit(f"{prefix}: split_fixed_usd must be a positive USD amount in whole cents")
    only_meta = raw.get("split_fixed_only_meta")
    if "split_fixed_only_meta" in raw and not isinstance(only_meta, dict):
        raise SystemExit(f"{prefix}: split_fixed_only_meta must be a mapping")
    return (
        str(raw["split_account"]),
        fixed.quantize(Decimal("0.01")),
        {str(k): str(v) for k, v in only_meta.items()} if only_meta is not None else None,
    )


def load_rules(path: Path) -> list[Rule]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rules: list[Rule] = []
    for raw in data.get("rules") or []:
        amount = raw.get("amount")
        direction = raw.get("direction")
        if direction is not None and str(direction) not in {"in", "out"}:
            raise SystemExit(f"{path}: rule {raw.get('match')!r}: direction must be in or out")
        account = str(raw["account"])
        min_date = parse_rule_date(raw.get("min_date"), path, raw.get("match"), "min_date")
        max_date = parse_rule_date(raw.get("max_date"), path, raw.get("match"), "max_date")
        if min_date is not None and max_date is not None and min_date > max_date:
            raise SystemExit(
                f"{path}: rule {raw.get('match')!r}: min_date {min_date} is after max_date {max_date}"
            )
        split_account, split_fixed_usd, split_fixed_only_meta = parse_rule_split(raw, path)
        owner_transfer = parse_owner_transfer(raw.get("owner_transfer"), path, raw.get("match"))
        rules.append(
            Rule(
                pattern=re.compile(raw["match"]),
                account=account,
                source=(str(raw["source"]) if raw.get("source") else None),
                source_regex=bool(raw.get("source_regex")),
                amount=(Decimal(str(amount)) if amount is not None else None),
                direction=(str(direction) if direction is not None else None),
                meta={str(k): str(v) for k, v in (raw.get("meta") or {}).items()},
                resolves_transfer=bool(raw.get("resolves_transfer"))
                or account.split(":", 1)[0] in {"Assets", "Liabilities", "Equity"},
                min_date=min_date,
                max_date=max_date,
                split_account=split_account,
                split_fixed_usd=split_fixed_usd,
                split_fixed_only_meta=split_fixed_only_meta,
                owner_transfer=owner_transfer,
                manual_review=bool(raw.get("manual_review")),
            )
        )
    return rules


def parse_owner_transfer(raw: object, path: Path, match: object) -> dict | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise SystemExit(f"{path}: rule {match!r}: owner_transfer must be a mapping")
    for key in ("account", "match"):
        if not raw.get(key):
            raise SystemExit(f"{path}: rule {match!r}: owner_transfer requires {key}")
    window = raw.get("window_days", 5)
    if isinstance(window, bool) or not isinstance(window, int) or window < 0:
        raise SystemExit(f"{path}: rule {match!r}: owner_transfer window_days must be a non-negative integer")
    return {
        "account": str(raw["account"]),
        "match": re.compile(str(raw["match"])),
        "name_match": re.compile(str(raw["name_match"])) if raw.get("name_match") else None,
        "generic_match": re.compile(str(raw["generic_match"])) if raw.get("generic_match") else None,
        "window_days": window,
    }


def _owner_base_match(rule: Rule, txn: RawTxn) -> bool:
    if rule.source and not (
        re.search(rule.source, txn.source_account) if rule.source_regex else rule.source == txn.source_account
    ):
        return False
    if rule.min_date and txn.date < rule.min_date:
        return False
    if rule.max_date and txn.date > rule.max_date:
        return False
    if rule.amount is not None and txn.amount != rule.amount:
        return False
    if rule.direction == "in" and txn.amount <= 0:
        return False
    if rule.direction == "out" and txn.amount >= 0:
        return False
    return any(f and rule.pattern.search(f) for f in (txn.merchant, txn.name))


def prepare_owner_transfers(
    rules: list[Rule],
    new_txns: list[RawTxn],
    parsed: list[RawTxn],
    root: Path,
    entries: list[AccountMapEntry] | None = None,
) -> None:
    """Resolve owner-transfer rules using posted outflows or the sender's name.

    Each outflow can support only one incoming payment. Ambiguous matches are
    left unresolved so later rules can send them to manual review.
    """
    if not any(
        r.owner_transfer and any(_owner_base_match(r, t) for t in new_txns)
        for r in rules
    ):
        return
    from beancount.parser import parser
    from beancount.core import data

    ledger = []
    for path in sorted((root / "transactions").glob("*.beancount")):
        loaded, errors, _ = parser.parse_file(str(path))
        if errors:
            raise SystemExit(f"{path}: cannot read ledger for owner-transfer matching: {errors[0]}")
        ledger.extend(e for e in loaded if isinstance(e, data.Transaction))

    historical: list[RawTxn] = []
    history_loaded = False

    for rule in rules:
        rule.owner_matches = {}
        cfg = rule.owner_transfer
        if not cfg:
            continue
        targets = [t for t in new_txns if not t.pending and _owner_base_match(rule, t)]
        if not targets:
            continue

        # id -> (date, signed amount, currency)
        outflows: dict[str, tuple[date, Decimal, str]] = {}

        def add_rows(rows: list[RawTxn]) -> None:
            for t in rows:
                if t.pending or t.source_account != cfg["account"] or t.amount >= 0:
                    continue
                if any(f and cfg["match"].search(f) for f in (t.name, t.merchant)):
                    outflows.setdefault(t.plaid_id, (t.date, t.amount, t.currency))

        add_rows(parsed)
        used: set[str] = set()
        legacy = []
        for e in ledger:
            ident = str(e.meta.get("plaid_id") or e.meta.get("txn_id") or "")
            linked = e.meta.get("owner_transfer_match")
            if linked:
                used.add(str(linked))
            text = " ".join(str(x) for x in (e.payee, e.narration) if x)
            for n, post in enumerate(e.postings):
                if post.units is None:
                    continue
                if post.account == cfg["account"] and post.units.number < 0 and cfg["match"].search(text):
                    key = ident or f"ledger:{e.meta.get('filename')}:{e.meta.get('lineno')}:{n}"
                    outflows.setdefault(key, (e.date, post.units.number, post.units.currency))
                if (
                    not linked and rule.source == post.account and post.units.number > 0
                    and (rule.amount is None or post.units.number == rule.amount)
                    and rule.pattern.search(text)
                    and any(q.account == rule.account for q in e.postings)
                ):
                    legacy.append((e.date, post.units.number, post.units.currency))

        def candidates(when: date, amount: Decimal, currency: str) -> list[str]:
            found = []
            for key, (day, value, cur) in outflows.items():
                if key in used or cur != currency or value != -amount:
                    continue
                delta = (when - day).days
                if 0 <= delta <= cfg["window_days"]:
                    found.append((delta, day, key))
            return [key for _, _, key in sorted(found)]

        # Saved Finance exports may contain an outflow that was imported earlier
        # or supplied separately. Only read them when the current input lacks
        # an outflow near one of the targets.
        need_history = any(
            not candidates(t.date, t.amount, t.currency) for t in targets
        ) or any(not candidates(*item) for item in legacy)
        if need_history and entries is not None:
            if not history_loaded:
                history_dir = root / "imports" / "plaid"
                paths = discover_csvs(history_dir, []) if history_dir.exists() else []
                for path in paths:
                    rows, errs, _, _ = parse_files([path], entries, "USD")
                    if not errs:
                        historical.extend(rows)
                history_loaded = True
            add_rows(historical)

        # Reserve outflows already used by older ledger entries.
        for item in sorted(legacy):
            cs = candidates(*item)
            if cs:
                used.add(cs[0])

        unnamed: list[RawTxn] = []
        for t in sorted(targets, key=lambda x: (x.date, x.plaid_id)):
            fields = [f for f in (t.name, t.merchant, t.owner_details) if f]
            if cfg["name_match"] and any(cfg["name_match"].search(f) for f in fields):
                meta = {"owner_transfer_evidence": "owner named as sender"}
                cs = candidates(t.date, t.amount, t.currency)
                if len(cs) == 1:
                    used.add(cs[0])
                    meta["owner_transfer_match"] = cs[0]
                rule.owner_matches[t.plaid_id] = meta
            else:
                generic = cfg["generic_match"]
                primary = t.name or t.merchant
                if generic:
                    if not generic.search(primary):
                        continue
                    # Additional descriptive text that names another party makes
                    # the deposit non-generic; don't pair it by amount alone.
                    extras = [f for f in (t.merchant, t.owner_details) if f]
                    if any(not generic.search(f) for f in extras):
                        continue
                unnamed.append(t)

        options = {t.plaid_id: candidates(t.date, t.amount, t.currency) for t in unnamed}
        counts: dict[str, int] = defaultdict(int)
        for cs in options.values():
            for key in cs:
                counts[key] += 1
        for t in unnamed:
            cs = options[t.plaid_id]
            if len(cs) == 1 and counts[cs[0]] == 1:
                key = cs[0]
                used.add(key)
                rule.owner_matches[t.plaid_id] = {
                    "owner_transfer_evidence": "matching outflow from " + cfg["account"],
                    "owner_transfer_match": key,
                }


def load_transfer_config(path: Path) -> TransferConfig:
    if not path.exists():
        return TransferConfig(3, [], None, None, None, None)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    pairs: list[TransferPair] = []
    for raw in data.get("pairs") or []:
        accts = [str(a) for a in raw.get("accounts") or []]
        if len(accts) != 2:
            raise SystemExit(f"{path}: pair {raw.get('id')!r} must list exactly two accounts")
        regexes: dict[str, re.Pattern[str]] = {}
        for acct, pat in (raw.get("name_regex") or {}).items():
            regexes[str(acct)] = re.compile(pat)
        pairs.append(
            TransferPair(id=str(raw["id"]), accounts=(accts[0], accts[1]), name_regex=regexes)
        )
    review = data.get("review") or {}

    def maybe_re(key: str) -> re.Pattern[str] | None:
        val = review.get(key)
        return re.compile(val) if val else None

    return TransferConfig(
        window_days=int(data.get("window_days") or 3),
        pairs=pairs,
        review_name=maybe_re("name_regex"),
        review_category=maybe_re("category_regex"),
        liability_name=maybe_re("liability_name_regex"),
        liability_category=maybe_re("liability_category_regex"),
    )


def _institution_matches(entry: AccountMapEntry, institution: str | None) -> bool:
    if not institution:
        return False
    hay = institution.strip().lower()
    for name in [entry.institution, *entry.aliases]:
        if not name:
            continue
        needle = name.strip().lower()
        if needle == hay or needle in hay or hay in needle:
            return True
    return False


def resolve_account(
    entries: list[AccountMapEntry],
    *,
    account_id: str | None,
    last4: str | None,
    institution: str | None,
    account_name: str | None,
    filename: str,
) -> AccountMapEntry | None:
    if account_id:
        hits = [e for e in entries if e.plaid_account_id and e.plaid_account_id == account_id]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            return None

    if last4:
        last4_hits = [e for e in entries if e.last4 == last4]
        if last4_hits and institution:
            inst_hits = [e for e in last4_hits if _institution_matches(e, institution)]
            if len(inst_hits) == 1:
                return inst_hits[0]
        if len(last4_hits) == 1:
            return last4_hits[0]

    file_re_hits = [e for e in entries if e.filename_regex and e.filename_regex.search(filename)]
    if len(file_re_hits) == 1:
        return file_re_hits[0]

    if account_name:
        hint_hits = [
            e
            for e in entries
            if any(h.lower() in account_name.lower() for h in e.match_hints)
        ]
        if institution:
            narrowed = [e for e in hint_hits if _institution_matches(e, institution)]
            if len(narrowed) == 1:
                return narrowed[0]
        if len(hint_hits) == 1:
            return hint_hits[0]

    if institution and not last4:
        inst_hits = [e for e in entries if _institution_matches(e, institution) and not e.last4]
        if len(inst_hits) == 1:
            return inst_hits[0]
        if account_name:
            hinted = [
                e
                for e in inst_hits
                if any(h.lower() in account_name.lower() for h in e.match_hints)
            ]
            if len(hinted) == 1:
                return hinted[0]

    lower_name = filename.lower()
    file_hits: list[AccountMapEntry] = []
    stem = Path(filename).stem
    for e in entries:
        if e.filename_regex and e.filename_regex.search(filename):
            file_hits.append(e)
        elif e.last4 and re.search(rf"(?<!\d){re.escape(e.last4)}(?!\d)", stem):
            file_hits.append(e)
        elif e.match_hints and any(h.lower() in lower_name for h in e.match_hints):
            file_hits.append(e)
    if institution:
        narrowed = [e for e in file_hits if _institution_matches(e, institution)]
        if len(narrowed) == 1:
            return narrowed[0]
    # Prefer a regex exact filename match if several hits.
    exact = [e for e in file_hits if e.filename_regex and e.filename_regex.search(filename)]
    if len(exact) == 1:
        return exact[0]
    if len(file_hits) == 1:
        return file_hits[0]
    return None


def match_rule(rules: list[Rule], txn: RawTxn) -> Rule | None:
    text_fields = [txn.merchant, txn.name]
    for rule in rules:
        if rule.min_date is not None and txn.date < rule.min_date:
            continue
        if rule.max_date is not None and txn.date > rule.max_date:
            continue
        if rule.source:
            if rule.source_regex:
                if not re.search(rule.source, txn.source_account):
                    continue
            elif rule.source != txn.source_account:
                continue
        if rule.amount is not None and txn.amount != rule.amount:
            continue
        if rule.direction == "in" and txn.amount <= 0:
            continue
        if rule.direction == "out" and txn.amount >= 0:
            continue
        if rule.owner_transfer is not None:
            if txn.plaid_id in rule.owner_matches and _owner_base_match(rule, txn):
                return rule
            continue
        if rule.manual_review and txn.owner_details and rule.pattern.search(txn.owner_details):
            return rule
        if any(field and rule.pattern.search(field) for field in text_fields):
            return rule
    return None


def apply_rule(rules: list[Rule], txn: RawTxn) -> str | None:
    rule = match_rule(rules, txn)
    return rule.account if rule else None


def rule_split_postings(
    rule: Rule | None, txn: RawTxn
) -> tuple[list[tuple[str, Decimal, str]] | None, dict[str, str]]:
    """Return split postings and the rule metadata for one transaction.

    Incoming rows are treated as refunds and allocated in reverse.
    """
    if rule is None:
        return None, {}
    if rule.split_account is None or rule.split_fixed_usd is None:
        return None, rule.meta
    if txn.currency != "USD":
        raise SystemExit(
            f"{txn.path}: {txn.plaid_id}: fixed split requires USD, got {txn.currency}"
        )
    total = txn.amount.copy_abs().quantize(Decimal("0.01"))
    if total <= rule.split_fixed_usd:
        meta = (
            rule.split_fixed_only_meta
            if rule.split_fixed_only_meta is not None
            else rule.meta
        )
        return [
            (txn.source_account, txn.amount, txn.currency),
            (rule.split_account, -txn.amount, txn.currency),
        ], meta
    fixed = rule.split_fixed_usd
    remainder = total - fixed
    if txn.amount > 0:
        fixed = -fixed
        remainder = -remainder
    return [
        (txn.source_account, txn.amount, txn.currency),
        (rule.split_account, fixed, txn.currency),
        (rule.account, remainder, txn.currency),
    ], rule.meta


def default_other_account(txn: RawTxn) -> str:
    if txn.amount < 0:
        return "Expenses:Uncategorized"
    return "Income:Uncategorized"


def text_blob(txn: RawTxn) -> str:
    return " ".join(p for p in (txn.merchant, txn.name) if p)


def discover_csvs(input_dir: Path, extra: list[Path]) -> list[Path]:
    paths: list[Path] = []
    if extra:
        for p in extra:
            if p.is_dir():
                paths.extend(sorted(p.rglob("*.csv")))
                paths.extend(sorted(p.rglob("*.CSV")))
            else:
                paths.append(p)
    elif input_dir.exists():
        paths.extend(sorted(input_dir.rglob("*.csv")))
        paths.extend(sorted(input_dir.rglob("*.CSV")))
    seen: set[Path] = set()
    out: list[Path] = []
    for p in paths:
        rp = p.resolve()
        if rp in seen or p.name.startswith("."):
            continue
        seen.add(rp)
        out.append(p)
    return out


def read_csv_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    raw = path.read_text(encoding="utf-8-sig")
    sample = raw[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(StringIO(raw), dialect=dialect)
    if not reader.fieldnames:
        return [], ["empty or missing header"]
    rows: list[dict[str, str]] = []
    for raw_row in reader:
        row: dict[str, str] = {}
        for k, v in raw_row.items():
            if k is None:
                continue
            row[norm_key(k)] = "" if v is None else str(v).strip()
        rows.append(row)
    return rows, []


def collect_existing_plaid_ids(txns_dir: Path) -> set[str]:
    ids: set[str] = set()
    if not txns_dir.exists():
        return ids
    pattern = re.compile(r'^\s*plaid_id(?:_match)?\s*:\s*"?([^"\s]+)"?\s*$')
    for path in sorted(txns_dir.glob("*.beancount")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = pattern.match(line)
            if m:
                ids.add(m.group(1))
    return ids


def escape_beancount_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def format_amount(amount: Decimal, currency: str) -> str:
    quantized = amount.quantize(Decimal("0.01"))
    return f"{quantized} {currency}"


def format_meta(key: str, value: str) -> str:
    return f'  {key}: "{escape_beancount_string(value)}"\n'


def format_transaction(
    txn: RawTxn,
    other_account: str,
    *,
    extra_meta: dict[str, str] | None = None,
    tags: list[str] | None = None,
    postings: list[tuple[str, Decimal, str]] | None = None,
    date_override: date | None = None,
    payee: str | None = None,
    narration: str | None = None,
) -> str:
    payee_s = payee if payee is not None else txn.merchant
    narration_s = narration if narration is not None else (txn.name or txn.merchant or txn.plaid_id)
    payee_s = escape_beancount_string(payee_s)
    narration_s = escape_beancount_string(narration_s)
    when = date_override or txn.date
    tag_str = "".join(f" #{t}" for t in (tags or []))
    if payee_s and payee_s != narration_s:
        header = f'{when} * "{payee_s}" "{narration_s}"{tag_str}'
    else:
        header = f'{when} * "{narration_s}"{tag_str}'
    meta = format_meta("plaid_id", txn.plaid_id)
    for key, value in (extra_meta or {}).items():
        if value not in (None, ""):
            meta += format_meta(key, value)
    if postings is None:
        postings = [
            (txn.source_account, txn.amount, txn.currency),
            (other_account, -txn.amount, txn.currency),
        ]
    body = "".join(
        f"  {account}  {format_amount(amount, currency)}\n" for account, amount, currency in postings
    )
    return f"{header}\n{meta}{body}"


def split_year_file(text: str) -> tuple[str, list[str]]:
    parts = re.split(r"(?=(?:^|\n)\d{4}-\d{2}-\d{2}\s)", text)
    header = ""
    blocks: list[str] = []
    for i, part in enumerate(parts):
        chunk = part.strip("\n")
        if not chunk.strip():
            continue
        if i == 0 and not re.match(r"\d{4}-\d{2}-\d{2}\s", chunk.lstrip()):
            header = chunk.strip() + "\n"
        else:
            blocks.append(chunk.strip() + "\n")
    return header, blocks


def block_sort_key(block: str) -> tuple[str, str]:
    first = block.splitlines()[0] if block else ""
    m = re.match(r"(\d{4}-\d{2}-\d{2})", first)
    d = m.group(1) if m else "9999-99-99"
    m2 = re.search(r'plaid_id:\s*"?([^"\s]+)"?', block)
    pid = m2.group(1) if m2 else first
    return (d, pid)


def write_year_file(path: Path, year: int, new_blocks: list[str]) -> None:
    if path.exists() and path.stat().st_size > 0:
        existing = path.read_text(encoding="utf-8")
        header, blocks = split_year_file(existing)
    else:
        header, blocks = "", []
    if not header.strip():
        header = HEADER.format(year=year)
    existing_ids: set[str] = set()
    kept: list[str] = []
    id_re = re.compile(r'plaid_id(?:_match)?\s*:\s*"?([^"\s]+)"?')
    for block in blocks:
        for m in id_re.finditer(block):
            existing_ids.add(m.group(1))
        kept.append(block)
    for block in new_blocks:
        ids = [m.group(1) for m in id_re.finditer(block)]
        if ids and any(i in existing_ids for i in ids):
            continue
        kept.append(block)
    kept.sort(key=block_sort_key)
    body = header.rstrip() + "\n\n" + "\n".join(b.rstrip() + "\n" for b in kept)
    if kept:
        path.write_text(body if body.endswith("\n") else body + "\n", encoding="utf-8")
    else:
        path.write_text(header if header.endswith("\n") else header + "\n", encoding="utf-8")


def find_bean_check(root: Path) -> str:
    for p in (root / ".venv" / "bin" / "bean-check", ROOT / ".venv" / "bin" / "bean-check"):
        if p.exists():
            return str(p)
    found = shutil.which("bean-check")
    return found or "bean-check"


def bean_check(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [find_bean_check(root), "--no-cache", str(root / "main.beancount")],
        cwd=root,
        capture_output=True,
        text=True,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def parse_files(
    paths: list[Path],
    entries: list[AccountMapEntry],
    default_currency: str,
) -> tuple[list[RawTxn], list[str], int, int]:
    txns: list[RawTxn] = []
    errors: list[str] = []
    n_pending = 0
    n_zero = 0
    for path in paths:
        try:
            rows, read_errors = read_csv_rows(path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{path}: cannot read CSV: {exc}")
            continue
        for err in read_errors:
            errors.append(f"{path}: {err}")
        file_account = resolve_account(
            entries,
            account_id=None,
            last4=None,
            institution=None,
            account_name=None,
            filename=path.name,
        )
        for lineno, row in enumerate(rows, start=2):
            pending = parse_bool(first_col(row, PENDING_COLUMNS))
            if pending:
                n_pending += 1
                continue
            plaid_id = first_col(row, ID_COLUMNS)
            date_s = first_col(row, DATE_COLUMNS)
            amount_s = first_col(row, AMOUNT_COLUMNS)
            if not plaid_id or not date_s or amount_s is None:
                errors.append(
                    f"{path}:{lineno}: missing id/date/amount "
                    f"(id={plaid_id!r} date={date_s!r} amount={amount_s!r})"
                )
                continue
            try:
                when = parse_date(date_s)
            except ValueError as exc:
                errors.append(f"{path}:{lineno}: {exc}")
                continue
            try:
                raw_amount = parse_amount(amount_s)
            except (InvalidOperation, ValueError) as exc:
                errors.append(f"{path}:{lineno}: bad amount {amount_s!r}: {exc}")
                continue
            if raw_amount == 0:
                n_zero += 1
                continue
            name = first_col(row, NAME_COLUMNS) or ""
            merchant = first_col(row, MERCHANT_COLUMNS) or ""
            currency = (first_col(row, CURRENCY_COLUMNS) or default_currency).upper()
            account_id = first_col(row, ACCOUNT_ID_COLUMNS)
            last4 = last4_from(first_col(row, LAST4_COLUMNS))
            institution = first_col(row, INSTITUTION_COLUMNS)
            account_name = first_col(row, ACCOUNT_NAME_COLUMNS)
            mapped = resolve_account(
                entries,
                account_id=account_id,
                last4=last4,
                institution=institution,
                account_name=account_name,
                filename=path.name,
            ) or file_account
            if mapped is None:
                errors.append(
                    f"{path}:{lineno}: cannot resolve account "
                    f"(id={account_id!r} last4={last4!r} institution={institution!r} "
                    f"account_name={account_name!r} file={path.name})"
                )
                continue
            amount = -raw_amount if mapped.sign == "invert" else raw_amount
            vg_type = first_col(row, TYPE_COLUMNS) or ""
            ticker = first_col(row, TICKER_COLUMNS) or ""
            # Don't use NAME_COLUMNS for security_name on bank files; only portfolio cols.
            security_name = first_col(row, ("security_name", "security")) or ""
            txns.append(
                RawTxn(
                    plaid_id=plaid_id,
                    date=when,
                    amount=amount,
                    raw_amount=raw_amount,
                    name=name or security_name,
                    merchant=merchant or security_name,
                    pending=False,
                    source_account=mapped.beancount,
                    currency=currency,
                    path=path,
                    category=parse_category(first_col(row, CATEGORY_COLUMNS)),
                    direction=(first_col(row, DIRECTION_COLUMNS) or ""),
                    vg_type=vg_type.lower(),
                    ticker=ticker,
                    security_name=security_name,
                    price=try_parse_amount(first_col(row, PRICE_COLUMNS)),
                    quantity=try_parse_amount(first_col(row, QUANTITY_COLUMNS)),
                    fees=try_parse_amount(first_col(row, FEES_COLUMNS)),
                    handler=mapped.handler,
                    cash_account=mapped.cash_account or mapped.beancount,
                    securities_account=mapped.securities_account,
                    dividend_account=mapped.dividend_account or "Income:Personal:Dividends",
                    owner_details=" ".join(dict.fromkeys(
                        str(row[k]).strip()
                        for k in ("description", "original_description", "original_name", "memo", "details")
                        if row.get(k) not in (None, "") and str(row[k]).strip()
                    )),
                )
            )
    return txns, errors, n_pending, n_zero


def looks_like_transfer(txn: RawTxn, cfg: TransferConfig) -> bool:
    blob = text_blob(txn)
    is_liability = txn.source_account.startswith("Liabilities:")
    if is_liability:
        if cfg.liability_name and blob and cfg.liability_name.search(blob):
            return True
        if cfg.liability_category and txn.category and cfg.liability_category.search(txn.category):
            return True
        return False
    if cfg.review_name and blob and cfg.review_name.search(blob):
        return True
    if cfg.review_category and txn.category and cfg.review_category.search(txn.category):
        return True
    return False


def _name_ok(txn: RawTxn, pair: TransferPair) -> bool:
    pat = pair.name_regex.get(txn.source_account)
    if not pat:
        return True
    return bool(pat.search(text_blob(txn)))


def _hint_score(txn: RawTxn, other_account: str, entries: list[AccountMapEntry]) -> int:
    blob = text_blob(txn).lower()
    score = 0
    other = next((e for e in entries if e.beancount == other_account), None)
    names = []
    if other:
        names.extend([other.institution or "", *(other.aliases or [])])
        # Last path component of the account (Savings, Checking, Brokerage…)
        names.extend(other_account.split(":"))
    for name in names:
        token = (name or "").strip().lower()
        if len(token) >= 4 and token in blob:
            score += 1
    return score


def match_transfers(
    txns: list[RawTxn],
    cfg: TransferConfig,
    entries: list[AccountMapEntry],
) -> tuple[list[tuple[RawTxn, RawTxn, TransferPair]], list[RawTxn]]:
    by_id = {t.plaid_id: t for t in txns}
    used: set[str] = set()
    candidates: list[tuple[int, int, str, str, str]] = []
    # (date_dist, -hint, pair_id, id_a, id_b)
    for pair in cfg.pairs:
        a_acct, b_acct = pair.accounts
        side_a = [t for t in txns if t.source_account == a_acct and _name_ok(t, pair)]
        side_b = [t for t in txns if t.source_account == b_acct and _name_ok(t, pair)]
        for ta in side_a:
            for tb in side_b:
                if ta.amount + tb.amount != 0:
                    continue
                if ta.currency != tb.currency:
                    continue
                dist = abs((ta.date - tb.date).days)
                if dist > cfg.window_days:
                    continue
                hint = _hint_score(ta, b_acct, entries) + _hint_score(tb, a_acct, entries)
                candidates.append((dist, -hint, pair.id, ta.plaid_id, tb.plaid_id))
    candidates.sort()
    pairs_by_id = {p.id: p for p in cfg.pairs}
    matches: list[tuple[RawTxn, RawTxn, TransferPair]] = []
    for dist, _neg_hint, pair_id, id_a, id_b in candidates:
        if id_a in used or id_b in used:
            continue
        used.add(id_a)
        used.add(id_b)
        matches.append((by_id[id_a], by_id[id_b], pairs_by_id[pair_id]))
    remaining = [t for t in txns if t.plaid_id not in used]
    return matches, remaining


def usable_lots(txn: RawTxn) -> bool:
    qty = txn.quantity or Decimal(0)
    price = txn.price or Decimal(0)
    return qty != 0 and price != 0


def format_lots_posting(txn: RawTxn, units_account: str) -> str | None:
    """Return a commodity posting if qty and price are usable, else None."""
    if not usable_lots(txn) or not txn.ticker:
        return None
    qty = txn.quantity or Decimal(0)
    price = txn.price or Decimal(0)
    # Sign of units follows cash: a buy (cash out, amount < 0) acquires positive units.
    if txn.amount < 0 and qty < 0:
        qty = -qty
    if txn.amount > 0 and qty > 0:
        # a sale / dividend in shares: keep as provided
        pass
    ticker = re.sub(r"[^A-Z0-9.\-]", "", txn.ticker.upper()) or txn.ticker
    cost = f"{{{price.quantize(Decimal('0.0001'))} {txn.currency}}}"
    return f"  {units_account}  {qty} {ticker} {cost}\n"


def build_vanguard_block(txn: RawTxn) -> tuple[str, str]:
    """Return (block, kind) for a portfolio row. kind in buy, dividend, cash, lots-buy."""
    cash = txn.cash_account or txn.source_account
    securities = txn.securities_account or "Assets:Brokerage:Securities"
    dividend = txn.dividend_account or "Income:Personal:Dividends"
    ticker = txn.ticker or ""
    sec = txn.security_name or ticker
    vg_type = (txn.vg_type or "").lower()
    extra = {}
    if vg_type:
        extra["vg_type"] = vg_type
    if ticker:
        extra["ticker"] = ticker

    # A "cash" outflow tagged with a fund ticker (e.g. VMFXX after a CUR:USD
    # contribution) is the settlement fund buy, not an expense.
    fund_cash_out = (
        vg_type == "cash"
        and txn.amount < 0
        and bool(ticker)
        and not ticker.upper().startswith("CUR:")
    )
    # Buys (or any row with usable lots and cash leaving): try to book units.
    if vg_type == "buy" or fund_cash_out or (vg_type in {"reinvest", "sell"} and usable_lots(txn)):
        lots = format_lots_posting(txn, f"{securities.rsplit(':', 1)[0]}:{ticker}" if ticker else securities)
        if lots:
            # Post cash + commodity; residual fees stay in cash by construction.
            payee = sec or "Brokerage"
            narration = f"{vg_type or 'buy'} {ticker}".strip()
            header_date = txn.date
            tag = ""
            header = f'{header_date} * "{escape_beancount_string(payee)}" "{escape_beancount_string(narration)}"{tag}'
            meta = format_meta("plaid_id", txn.plaid_id)
            for k, v in extra.items():
                meta += format_meta(k, v)
            cash_line = f"  {cash}  {format_amount(txn.amount, txn.currency)}\n"
            return f"{header}\n{meta}{lots}{cash_line}", "lots-buy"
        # No usable qty/price: move USD into the securities bucket.
        return (
            format_transaction(
                txn,
                securities,
                extra_meta=extra,
                postings=[
                    (securities, -txn.amount, txn.currency),
                    (cash, txn.amount, txn.currency),
                ],
                payee=sec or "Brokerage",
                narration=f"{vg_type or 'buy'} {ticker} (cash only; no qty/price)".strip(),
            ),
            "buy",
        )

    # Cash in that is not later matched as a bank transfer: treat as a dividend
    # (or interest distribution) when it is an unmatched inflow.
    if vg_type in {"dividend", "reinvest"} or (
        vg_type == "cash" and txn.amount > 0
    ):
        # If this is later transfer-matched, this block is unused.
        return (
            format_transaction(
                txn,
                dividend,
                extra_meta=extra,
                postings=[
                    (cash, txn.amount, txn.currency),
                    (dividend, -txn.amount, txn.currency),
                ],
                payee=sec or "Brokerage",
                narration=txn.name or f"dividend {ticker}".strip(),
            ),
            "dividend",
        )

    # Other cash movements (outflows, unknown types): leave to default/rules,
    # but keep the cash subaccount as the source.
    txn.source_account = cash
    return (
        format_transaction(
            txn,
            default_other_account(txn),
            extra_meta=extra,
            payee=sec or "Brokerage",
            narration=txn.name or f"{vg_type or 'cash'} {ticker}".strip(),
        ),
        "cash",
    )


def format_transfer_block(a: RawTxn, b: RawTxn, pair: TransferPair) -> str:
    when = min(a.date, b.date)
    extra = {
        "plaid_id_match": b.plaid_id,
        "transfer_pair": pair.id,
    }
    if a.date != b.date:
        extra["other_date"] = b.date.isoformat()
    payee = "Transfer"
    left = text_blob(a).strip()
    right = text_blob(b).strip()
    narration = " / ".join(p for p in (left, right) if p) or pair.id
    # Keep the original source amounts (already sign-adjusted).
    return format_transaction(
        a,
        b.source_account,
        extra_meta=extra,
        date_override=when,
        payee=payee,
        narration=narration,
        postings=[
            (a.source_account, a.amount, a.currency),
            (b.source_account, b.amount, b.currency),
        ],
    )


def write_review_file(path: Path, rows: list[RawTxn]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Unmatched transfer-looking rows (for review)",
        "# Generated by scripts/import_plaid.py. Replaced on each import.",
        f"# count: {len(rows)}",
        "",
    ]
    for txn in sorted(rows, key=lambda t: (t.date, t.plaid_id)):
        lines.append(
            f"{txn.date}  {txn.source_account}  {format_amount(txn.amount, txn.currency)}  "
            f"plaid_id={txn.plaid_id}  category={txn.category}  "
            f"name={text_blob(txn)}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="Ledger root")
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=None,
        help="Directory to scan recursively for CSVs (default: <root>/imports/plaid)",
    )
    parser.add_argument(
        "csv",
        nargs="*",
        type=Path,
        help="Specific CSV files or directories (skips the default scan)",
    )
    parser.add_argument("--map", dest="map_path", type=Path, default=None)
    parser.add_argument("--rules", dest="rules_path", type=Path, default=None)
    parser.add_argument("--transfers", dest="transfers_path", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Print actions; do not write")
    parser.add_argument(
        "--no-check",
        action="store_true",
        help="Skip bean-check (not recommended)",
    )
    args = parser.parse_args(argv)

    root: Path = args.root.resolve()
    input_dir = (args.input_dir or (root / "imports" / "plaid")).resolve()
    map_path = args.map_path or (root / "accounts-map.yaml")
    rules_path = args.rules_path or (root / "rules" / "rules.yaml")
    transfers_path = args.transfers_path or (root / "rules" / "transfers.yaml")
    txns_dir = root / "transactions"
    review_path = root / "reviews" / "unmatched-transfers.txt"

    entries = load_account_map(map_path)
    rules = load_rules(rules_path)
    transfer_cfg = load_transfer_config(transfers_path)
    csv_paths = discover_csvs(input_dir, [p for p in args.csv])

    if not csv_paths:
        print("no CSV files found", file=sys.stderr)
        if not args.no_check and not args.dry_run:
            rc, output = bean_check(root)
            if output.strip():
                sys.stderr.write(output)
            return rc
        return 0

    existing_ids = collect_existing_plaid_ids(txns_dir)
    parsed, errors, n_pending, n_zero = parse_files(csv_paths, entries, "USD")
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        print(
            f"import aborted: {len(errors)} row/file error(s); no files written",
            file=sys.stderr,
        )
        return 2

    seen_batch: set[str] = set()
    new_txns: list[RawTxn] = []
    n_duped = 0
    for txn in parsed:
        if txn.plaid_id in existing_ids or txn.plaid_id in seen_batch:
            n_duped += 1
            continue
        seen_batch.add(txn.plaid_id)
        new_txns.append(txn)

    prepare_owner_transfers(rules, new_txns, parsed, root, entries)
    matches, remaining = match_transfers(new_txns, transfer_cfg, entries)
    n_matched_rows = 2 * len(matches)

    blocks_by_year: dict[int, list[str]] = defaultdict(list)
    uncat_count = 0
    uncat_total = Decimal("0.00")
    unmatched_review: list[RawTxn] = []

    for a, b, pair in matches:
        block = format_transfer_block(a, b, pair)
        blocks_by_year[min(a.date, b.date).year].append(block)

    for txn in remaining:
        tags: list[str] = []
        extra_meta: dict[str, str] = {}
        if looks_like_transfer(txn, transfer_cfg):
            tags.append("transfer-review")
            extra_meta["transfer_review"] = "unmatched"
            unmatched_review.append(txn)

        if txn.handler == "vanguard_portfolio":
            block, _kind = build_vanguard_block(txn)
            # If we tagged for review, re-format dividend/cash/buy with the tag.
            if tags and " #transfer-review" not in block.split("\n", 1)[0]:
                first, rest = block.split("\n", 1)
                block = first + " #transfer-review\n" + rest
            if "transfer_review" in extra_meta and "transfer_review:" not in block:
                # insert meta after plaid_id line
                lines = block.splitlines(True)
                out = []
                inserted = False
                for line in lines:
                    out.append(line)
                    if not inserted and line.startswith("  plaid_id:"):
                        out.append(format_meta("transfer_review", "unmatched"))
                        inserted = True
                block = "".join(out)
        else:
            rule = match_rule(rules, txn)
            other = rule.account if rule else default_other_account(txn)
            if rule:
                if rule.resolves_transfer and "transfer-review" in tags:
                    tags.remove("transfer-review")
                    extra_meta.pop("transfer_review", None)
                    unmatched_review.remove(txn)
                    extra_meta["transfer_resolved"] = "rule"
            split_postings, rule_meta = rule_split_postings(rule, txn)
            extra_meta.update(rule_meta)
            if rule and rule.owner_transfer is not None:
                extra_meta.update(rule.owner_matches.get(txn.plaid_id, {}))
            if rule and rule.manual_review:
                tags.append("manual-review")
                if txn not in unmatched_review:
                    unmatched_review.append(txn)
            block = format_transaction(
                txn, other, extra_meta=extra_meta, tags=tags, postings=split_postings
            )

        # Count uncategorized legs (absolute amount of the uncategorized posting).
        if re.search(r"  (Expenses|Income):Uncategorized  ", block):
            uncat_count += 1
            m = re.search(r"  (?:Expenses|Income):Uncategorized  ([0-9.+-]+) ", block)
            if m:
                uncat_total += abs(Decimal(m.group(1)))

        blocks_by_year[txn.date.year].append(block)

    print(
        f"csvs={len(csv_paths)} parsed={len(parsed)} pending_skipped={n_pending} "
        f"zero_skipped={n_zero} duplicates={n_duped} new={len(new_txns)} "
        f"transfers_matched={len(matches)} transfer_rows={n_matched_rows} "
        f"unmatched_transfer_candidates={len(unmatched_review)} "
        f"uncategorized={uncat_count} uncategorized_total={uncat_total.quantize(Decimal('0.01'))}"
    )

    if args.dry_run:
        for year in sorted(blocks_by_year):
            print(f"; --- transactions/{year}.beancount ({len(blocks_by_year[year])} entries) ---")
            for block in blocks_by_year[year]:
                print(block.rstrip())
                print()
        print(f"; unmatched transfer candidates: {len(unmatched_review)}")
        return 0

    if not new_txns:
        if not args.no_check:
            rc, output = bean_check(root)
            if output.strip():
                sys.stderr.write(output)
            return rc
        return 0

    txns_dir.mkdir(parents=True, exist_ok=True)
    backups: dict[Path, bytes | None] = {}
    review_backup = review_path.read_bytes() if review_path.exists() else None
    try:
        for year, blocks in blocks_by_year.items():
            path = txns_dir / f"{year}.beancount"
            backups[path] = path.read_bytes() if path.exists() else None
            tmp = path.with_suffix(".beancount.tmp")
            if path.exists():
                shutil.copy2(path, tmp)
            else:
                tmp.write_text("", encoding="utf-8")
            write_year_file(tmp, year, blocks)
            tmp.replace(path)

        write_review_file(review_path, unmatched_review)

        if not args.no_check:
            rc, output = bean_check(root)
            if rc != 0:
                print("bean-check failed; rolling back year files", file=sys.stderr)
                if output.strip():
                    sys.stderr.write(output)
                raise RuntimeError("bean-check failed")
            if output.strip():
                sys.stderr.write(output)
    except Exception as exc:  # noqa: BLE001
        for path, original in backups.items():
            if original is None:
                if path.exists():
                    path.unlink()
            else:
                path.write_bytes(original)
            tmp = path.with_suffix(".beancount.tmp")
            if tmp.exists():
                tmp.unlink()
        if review_backup is None:
            if review_path.exists():
                review_path.unlink()
        else:
            review_path.write_bytes(review_backup)
        if str(exc) != "bean-check failed":
            print(f"import failed: {exc}", file=sys.stderr)
        return 1

    for year, blocks in blocks_by_year.items():
        print(f"wrote {len(blocks)} new entries to transactions/{year}.beancount")
    print(f"wrote {len(unmatched_review)} unmatched transfer candidate(s) to {review_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
