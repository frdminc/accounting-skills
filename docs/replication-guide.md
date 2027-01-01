# Replication guide: AI-assisted plain-text accounting with Beancount

This guide explains how to rebuild, from scratch, a multi-entity plain-text
accounting setup: a Beancount v3 ledger kept in Git, fed by bank exports
(Plaid-based aggregators or CSV downloads), categorized by rules, reviewed by
the owner, checked by `bean-check` and tests, and backed up nightly. An AI
assistant can operate it end to end; the owner only answers review questions.

All names, accounts and amounts in [`beancount-template/`](../beancount-template/)
are synthetic.

> General information, not tax or accounting advice. Confirm tax-line mappings
> and filing rules for your year and jurisdiction.

## 1. What you get

| Piece | Where |
| --- | --- |
| Starter ledger (accounts, sample data, queries, scripts, tests) | [`beancount-template/`](../beancount-template/) |
| Operating rules: guardrails, import loop, BQL recipes, close, errors | [`skills/beancount-operations/`](../skills/beancount-operations/SKILL.md) |
| Bookkeeping and tax checklists (US federal and Massachusetts) | [`skills/ma-us-accounting-taxes/`](../skills/ma-us-accounting-taxes/SKILL.md) |
| Massachusetts LLC formation and DBA-to-LLC move | [`skills/ma-llc-formation-ops/`](../skills/ma-llc-formation-ops/SKILL.md) |
| Small-business and startup loan preparation | [`skills/small-business-loan/`](../skills/small-business-loan/SKILL.md) |
| Research behind the skills | [`research/`](../research/) |

## 2. Install the toolchain

Requirements: Python 3.10+, Git, and optionally `just`, `age` and `rclone`.

```bash
git clone https://github.com/frdminc/accounting-skills
cp -r accounting-skills/beancount-template ~/ledger
cd ~/ledger
git init                      # keep your ledger in its own private history
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`requirements.txt` pins Beancount 3.2.3, beanquery 0.2.0, Fava 1.31, PyYAML and
pytest. Use the binaries under `.venv/bin` so versions stay fixed.

Check the starter ledger before changing anything:

```bash
.venv/bin/bean-check --no-cache main.beancount; echo "check=$?"   # must be 0
.venv/bin/pytest -q tests                                        # all pass
```

Keep the ledger private. Never push a ledger with real transactions to a public
repository; `imports/` (raw downloads) is gitignored by default.

## 3. Define your entities and accounts

1. Edit `chart.yaml`:
   - Replace the synthetic `assets` and `liabilities` with your bank, card,
     processor and brokerage accounts. Naming convention: institution, then
     Checking/Savings or the business name; cards are issuer + product + last 4.
   - Replace `businesses` with your businesses, one entry per Schedule C
     (sole proprietorships, DBAs, single-member LLCs taxed as disregarded
     entities). Use short names without spaces, e.g. `AcmeConsulting`.
   - Adjust `schedule_c` categories if needed. Each category's `line` becomes
     `schedule_c_line` metadata on the generated `open`.
   - Add `Equity:<Entity>:OwnerContributions` and `Equity:<Entity>:OwnerDraws`
     for each business.
2. Regenerate and check:

   ```bash
   .venv/bin/python scripts/gen-accounts.py
   .venv/bin/bean-check --no-cache main.beancount
   ```

3. Update entity names in `queries/business-totals.bql`, and the title in
   `main.beancount`.
4. Replace or delete `transactions/2026-sample.beancount` once you understand
   the patterns it shows.

Why one ledger with one tree per entity: transfers between entities and shared
personal accounts stay visible and reconcilable, and each entity still reports
separately because the entity is the second account component.

## 4. Wire bank feeds (Plaid or CSV)

1. Export transactions per account from your aggregator (a Plaid-based
   connector) or download CSVs from each bank. Treat banks as read-only:
   download only, never pay or move money.
2. Drop files in `imports/plaid/` (dated subfolders are fine).
3. Map each source account in `accounts-map.yaml`: Beancount account, last 4,
   institution and aliases, optional `plaid_account_id`, `filename_regex`, and
   `sign` (`cashflow` or `invert`). Confirm each source's sign convention on a
   known row before the first real import.
4. Dry run, then import:

   ```bash
   .venv/bin/python scripts/import_plaid.py --dry-run
   .venv/bin/python scripts/import_plaid.py
   .venv/bin/bean-check --no-cache main.beancount
   ```

What the importer does:

- Skips **pending** rows; they are imported once they post.
- **Dedupes on `plaid_id`** (or the source's transaction id) against every id
  already in `transactions/`, including `plaid_id_match` on merged transfers, and
  within the batch. Re-importing the same export adds nothing.
- Maps columns by common names, so most aggregator and bank CSV layouts work.
- Aborts without writing if any file cannot be mapped to an account.
- Writes year files via a temporary file, runs `bean-check`, and rolls back on
  failure.

For incremental imports, pull every mapped bank, credit card, loan, and
investment account, and follow every pagination cursor. Start several days
before the previous import to catch late-posting transactions; a posted
transaction may have a different id from its earlier pending version. Preserve
the exported amounts and apply sign conventions through the account map.
Pass a specific dated folder to both the dry run and the import to limit their
counts to that download. Transfer matching only pairs new rows within the same
import run. The unmatched-transfer review file is replaced by each import that
adds transactions, so use the ledger-wide review backlog query to find all
outstanding items. Check the diff before committing: rewriting a year file can
reorder earlier entries within the same day.

For older history without source ids, export CSVs from the bank and give each
row a stable hash id (date, signed amount, description, source account) before
importing, so dedupe still works.

## 5. Categorize with rules, review with the owner

- `rules/rules.yaml`: first matching rule wins. Rules can be limited by source
  account, exact amount or direction, and can attach metadata such as
  `review: "business-guess"` or `evidence`. Put specific rules (source + amount)
  before generic vendor rules.
- Rules also accept inclusive `min_date` and `max_date` (`YYYY-MM-DD`) for
  year-to-year changes, and `split_account` plus `split_fixed_usd` to divide a
  mixed charge between personal and business accounts. Record confidence with
  `business_confidence` (`high`, `medium`, `mixed`, `low`), and use
  `payment_source` and `review` to track business expenses paid personally.
  See "Categorization rules" in `beancount-template/README.md`.
- `rules/transfers.yaml`: account pairs whose opposite-sign rows of the same
  amount within `window_days` merge into one transfer with both ids. Rows that
  look like transfers but do not match are tagged `#transfer-review` and listed
  in `reviews/unmatched-transfers.txt`.
- Anything unmatched lands in `Expenses:Uncategorized` or
  `Income:Uncategorized`.
- Business assignment and personal-vs-business splits are judgment calls: the
  assistant proposes them with reasons, and the owner decides. Record decisions
  as rules and as `evidence` metadata.
- Personal spending paid from a business account is an owner draw; personal
  money put into a business is an owner contribution.

The review loop:

```bash
.venv/bin/bean-query main.beancount -f text < queries/review-backlog.bql
.venv/bin/python scripts/validate.py
```

Resolve each item: recategorize it, clear its `review:` metadata, and change a
`!` flag to `*` once decided.

### Owner transfers, manual review, and manual processor statements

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

## 6. Clearing accounts

When one side of a transfer or card payment posts before the other, park the
posted side against `Assets:Transfers:InTransit`. When the other side arrives,
the clearing balance returns to zero. A split purchase (part business, part
personal) can also be routed through `InTransit`, as the sample shows.

```bash
.venv/bin/bean-query main.beancount -f text < queries/transfer-clearing.bql
```

At each close, `InTransit` should be zero or explained item by item.

## 7. Reports

```bash
.venv/bin/python scripts/business_totals.py --year 2026
.venv/bin/bean-query main.beancount -f text < queries/business-totals.bql
.venv/bin/bean-query main.beancount -f text < queries/schedule-c-rollup.bql
.venv/bin/bean-query main.beancount -f text < queries/duplicate-plaid-ids.bql
.venv/bin/fava main.beancount
```

See [`beancount-template/queries/README.md`](../beancount-template/queries/README.md)
for what each query shows and the beanquery 0.2.0 caveat: a query read from
standard input is silently skipped if it starts with `-`, `#` or `;`.

Show the owner per-business totals after the first import period (for example
the last 90 days) and settle entity assignments before importing older history.

## 8. Checks, Git and close

- Run `bean-check --no-cache main.beancount` after every edit and import; any
  error means the change is not done.
- Run `pytest -q tests` after changing scripts, rules or the chart.
- Commit small, described steps. Never invent amounts, never force a
  reconciliation with `pad`, and never change closed periods without owner
  approval.
- Monthly close: import through month end, clear the review backlog, explain
  clearing balances, reconcile each account to its statement with a `balance`
  assertion dated the day after the statement end, then tag
  `closed-YYYY-MM`. See the beancount-operations skill for the full checklist.

## 9. Nightly backups

`scripts/backup.sh` builds a dated tarball of the ledger (including Git
history), encrypts it with [age](https://github.com/FiloSottile/age) when a
recipient is configured, writes a SHA-256 checksum, optionally uploads with
rclone, and keeps the newest copies. Configure it only through environment
variables:

```bash
LEDGER_DIR="$HOME/ledger" \
BACKUP_DIR="$HOME/ledger-backup" \
AGE_RECIPIENT="age1..." \
RCLONE_REMOTE="remote:Backups/ledger" \
KEEP=14 \
  "$HOME/ledger/scripts/backup.sh"
```

Schedule it with cron or a systemd timer. Keep the age identity (private key)
somewhere other than the backup location, and test a restore:

```bash
age -d -i identity.txt ledger-backup-<timestamp>.tgz.age | tar -tzf - | head
```

## 10. Install the skills for your AI assistant

Copy each skill folder into the skills directory your agent reads (many agents
use `skills/<name>/SKILL.md`), or point the agent at the files directly:

- `skills/beancount-operations/`
- `skills/ma-us-accounting-taxes/`
- `skills/ma-llc-formation-ops/`
- `skills/small-business-loan/`

Give the assistant these standing rules: banks are read-only; never send
messages, drafts only; never invent amounts; propose judgment calls and ask the
owner when unsure; run `bean-check` after every change.

## 11. Keeping a shared template current

If you publish your own sanitized template, update it whenever your ledger
layout, queries, scripts or rules change, and re-run the checks: `bean-check`,
every saved query, `pytest`, and a privacy scan for personal names, emails,
addresses, account masks, source ids, cloud folder ids and secrets.
