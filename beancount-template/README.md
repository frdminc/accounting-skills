# beancount-template

A working, self-contained starter ledger for **multi-entity** plain-text
accounting with [Beancount](https://beancount.github.io/) v3. It keeps one
account tree per business (each a separate Schedule C for a sole proprietor or
single-member LLC) plus personal finances, in one ledger loaded from one root
file.

Everything in this folder is **synthetic**: entity names (`Personal`,
`AcmeConsulting`, `NorthsideClub`), institutions (`Example Bank`, `Example
Card`, `ExamplePay`, `Example Brokerage`), account masks (`0001`–`0006`),
transaction ids (`synthetic-…`, `fake-…`) and amounts are made up.

See [../docs/replication-guide.md](../docs/replication-guide.md) for the full
setup walkthrough, and the [beancount-operations skill](../skills/beancount-operations/SKILL.md)
for operating rules.

## Quickstart

```bash
git clone https://github.com/frdminc/accounting-skills
cd accounting-skills/beancount-template
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/bean-check --no-cache main.beancount          # validate (exit code 0 = OK)
.venv/bin/bean-query main.beancount -f text < queries/schedule-c-rollup.bql
.venv/bin/python scripts/business_totals.py --year 2026 # per-business Schedule C totals
.venv/bin/python scripts/validate.py                   # check + duplicates + clearing + review backlog
.venv/bin/pytest -q tests                              # test suite
.venv/bin/fava main.beancount                          # web UI at http://localhost:5000
```

With [`just`](https://github.com/casey/just) installed, the same commands are
`just check`, `just query schedule-c-rollup`, `just totals`, `just validate`,
`just test`, `just fava`, `just import`, and `just gen-accounts`.

Try a synthetic import (dry run first):

```bash
.venv/bin/python scripts/import_plaid.py --dry-run imports/plaid/examples
.venv/bin/python scripts/import_plaid.py imports/plaid/examples
.venv/bin/bean-check --no-cache main.beancount
```

Imported rows land in `transactions/2026.beancount`; the hand-written sample
stays in `transactions/2026-sample.beancount`.

## Layout

| Path | Purpose |
| --- | --- |
| `main.beancount` | Title, operating currency, includes, `leafonly` and `check_commodity` plugins |
| `commodities.beancount` | Commodity declarations (`USD`) |
| `chart.yaml` | Source of truth for accounts: bank/card accounts, businesses, Schedule C categories, personal categories |
| `accounts.beancount` | `open` directives generated from `chart.yaml` (`scripts/gen-accounts.py`); do not edit by hand |
| `accounts-map.yaml` | Maps source accounts (Plaid/Finance ids, last 4 + institution, filename) to Beancount accounts, with sign convention |
| `transactions/2026-sample.beancount` | Synthetic sample: opening balances, owner contribution, client payment, SaaS expense, split personal/business purchase via `InTransit`, card payment cleared through `InTransit`, Pay-in-4 liability, `review:` items, a flagged `!` item, `plaid_id` dedupe metadata |
| `prices/prices.beancount` | Commodity prices (empty skeleton) |
| `rules/rules.yaml` | Merchant/name regex → account, with source/amount/direction filters and review metadata |
| `rules/transfers.yaml` | Transfer auto-match pairs and review patterns |
| `rules/*.example.yaml` | Pristine copies of the two rule files |
| `queries/` | Saved BQL queries (see `queries/README.md`; files must not start with `--` comments) |
| `scripts/import_plaid.py` | CSV importer: column mapping, pending skip, `plaid_id` dedupe, rules, transfer matching, `bean-check` with rollback |
| `scripts/gen-accounts.py` | Generates `accounts.beancount` from `chart.yaml` |
| `scripts/business_totals.py` | Per-business income and expense totals by Schedule C line |
| `scripts/validate.py` | Read-only validation: `bean-check`, duplicate ids across transactions, `InTransit` balance, review backlog |
| `scripts/backup.sh` | Encrypted (age) + optional cloud (rclone) backup, configured by environment variables |
| `imports/plaid/examples/` | Synthetic CSVs to try the importer; real drops go in `imports/plaid/`, which is gitignored |
| `tests/` | pytest suite and synthetic fixtures |

## Adding or renaming a business

Edit the `businesses` list in `chart.yaml` (one name per business), run
`just gen-accounts` (or `.venv/bin/python scripts/gen-accounts.py`), and update
the entity names in `queries/business-totals.bql`. Then add owner equity
accounts for the new business if you track contributions and draws, and map its
bank accounts in `chart.yaml` and `accounts-map.yaml`.

## Conventions

- One tree per entity: `Income:<Entity>:Revenue`, `Expenses:<Entity>:<Category>`,
  `Equity:<Entity>:OwnerContributions`, `Equity:<Entity>:OwnerDraws`.
- Each business income/expense `open` carries `schedule_c_line` (for example
  `"L27a"`), so reports roll up by tax line.
- `Assets:Transfers:InTransit` holds one side of a transfer or card payment
  until the other side posts. It should net to zero.
- Every imported transaction carries `plaid_id` (and `plaid_id_match` when two
  rows were merged into one transfer). Re-importing the same file adds nothing.
- Uncertain categorizations carry `review: "<reason>"`; unresolved entries can be
  flagged with `!`. Both show up in the review backlog.
- Personal spending paid from a business account is an owner draw, and personal
  money put into a business account is an owner contribution, not revenue.

## Categorization rules: date bounds, splits and confidence metadata

`rules/rules.yaml` applies the first matching rule. A rule can be limited by
`source` (exact account, or a regex with `source_regex: true`), `amount`,
`direction` (`in` or `out`), and date.

**Date bounds.** Optional `min_date` and `max_date` are inclusive ISO dates
(`YYYY-MM-DD`). A transaction before `min_date` or after `max_date` skips that
rule. Rules without bounds apply to every date. To change categorization at the
start of a year, set `max_date: "2026-12-31"` on the old rule and
`min_date: "2027-01-01"` on the new one. Invalid dates, or a `min_date` after
`max_date`, stop the import with an error.

**Fixed-amount splits.** Set both `split_account` and `split_fixed_usd` to put
up to that USD amount in `split_account` and any remainder in the rule's
`account`:

```yaml
  - match: '(?i)EXAMPLE CLOUD STORAGE'
    direction: out
    min_date: "2027-01-01"
    account: Expenses:AcmeConsulting:Other:Software
    split_account: Expenses:Personal:Subscriptions
    split_fixed_usd: "10.00"
    meta: {business_confidence: "high"}
```

A $35.00 charge books $10.00 to personal subscriptions and $25.00 to business
software. A charge of $10.00 or less goes entirely to `split_account` as a
single posting. Optional `split_fixed_only_meta` replaces `meta` in that case.
Incoming rows matching a split rule are treated as refunds and allocated in
reverse; use `direction: out` to limit the rule to charges. Splits require USD.

**Business-confidence and review metadata.**

| Metadata | Values | Meaning |
| --- | --- | --- |
| `business_confidence` | `high` | Clear business expense |
| `business_confidence` | `medium` | Likely business; verify the business share |
| `business_confidence` | `mixed` | Mixed personal/business use |
| `business_confidence` | `low` | Personal or primarily consumer spending |
| `payment_source` | `personal-card` | Business expense paid from a personal account |
| `review` | `reimburse-or-owner-contrib` | Reimburse the owner or record an owner contribution |
| `review` | `verify-business-pct` | Confirm the business-use percentage |
| `review` | `split-personal-business` | Allocate a mixed charge manually |

## Owner transfers, manual review, and manual processor statements

An amount or a generic bank description alone does not prove that a deposit is
an owner contribution. Add `owner_transfer` to such a rule:

- `name_match`: optional regex identifying the owner as the sender in the
  transaction name, merchant, or additional description.
- `account` and `match`: the account and description of the corresponding
  posted outflow. The amount must be equal and opposite, in the same currency.
- `window_days`: the deposit may arrive on the same day or up to this many days
  later (default 5).
- `generic_match`: optional regex; only deposits with this description can be
  paired by outflow.

The importer reads the current input, previously imported ledger transactions,
and saved exports under `imports/plaid/`. Pending rows are ignored, and each
outflow supports only one deposit. Ambiguous or unmatched deposits fall through
to later rules. Put a fallback rule after it with `manual_review: true`; that
tags the entry `#manual-review` and adds it to
`reviews/unmatched-transfers.txt`. See
`rules/categorization-rules.example.yaml` for synthetic examples.

Give each manually downloaded payment-processor account its own ledger account.
Record receipts gross to income, with the fee as a separate expense, and record
payouts to a bank as transfers through `Assets:Transfers:InTransit` on both
sides. If no statement establishes the balance, leave it unconfirmed: do not
create an opening amount or a balance assertion, and never use `pad`.

An asset in `chart.yaml` can set its own `open_date` and a `comments` list.
`scripts/gen-accounts.py` writes both to `accounts.beancount`, so the comments
survive regeneration.

## CSV columns and signs

The importer accepts common column-name variants (`id`/`transaction_id`/`plaid_id`,
`date`/`transaction_date`, `amount`, `name`/`description`, `merchant_name`,
`pending`, `account_id`/`liability_id`/`portfolio_id`, `account_last4`,
`institution`). Pending rows and zero-amount rows are skipped. If a file cannot
be mapped to an account, the import aborts and writes nothing.

Default sign (`sign: cashflow`): **+ = money in, − = money out**, posted as-is.
For a liability, a charge is negative and a payment is positive. Sources that
report card payments as negative get `sign: invert`.

The importer writes each year file to a temporary file, runs `bean-check`, and
rolls back on failure. `--dry-run` prints what would be written.

## Backup

```bash
LEDGER_DIR="$PWD" BACKUP_DIR="$HOME/ledger-backup" AGE_RECIPIENT="age1..." \
  RCLONE_REMOTE="remote:Backups/ledger" scripts/backup.sh
```

Without `AGE_RECIPIENT` the archive is unencrypted and the script warns.
