# Saved BQL queries

Run a saved query with:

```bash
.venv/bin/bean-query main.beancount -f text < queries/<name>.bql
```

**Important (beanquery 0.2.0):** when a query is read from standard input or
passed as an argument, `bean-query` treats the whole input as one shell command
line. If the first non-blank character is `-`, `#` or `;`, the input is silently
skipped: no output and exit code 0. So these files contain only the query, with
no leading `--` comment lines. Each file holds exactly one statement (a second
statement is a syntax error). A trailing `;` is fine.

| File | Purpose |
| --- | --- |
| `business-totals.bql` | Flat per-account income and expense totals for the business trees (`AcmeConsulting`, `NorthsideClub`). Schedule C line rollups: `schedule-c-rollup.bql`, or `just totals` (`scripts/business_totals.py --year 2026`). |
| `schedule-c-rollup.bql` | Per-business, per-year totals by `schedule_c_line` from each category's `open` metadata, via `open_meta(account, 'schedule_c_line')`. Income shows negative. A blank line means the account has no `schedule_c_line` (Personal, Uncategorized). Add `AND year = 2027` to restrict to one year. |
| `review-backlog.bql` | Postings to Uncategorized accounts, transactions with `review:` metadata, and `#transfer-review` transactions. Each posting is a row, so a two-leg transaction normally appears twice. |
| `transfer-clearing.bql` | Every leg of each transaction touching `Assets:Transfers:InTransit`, with the other account, `plaid_id`, `transfer_kind` and tags. Sum only the `Assets:Transfers:InTransit` rows for the clearing balance, which should be 0.00 or explained item by item. Balance only: `SELECT account, sum(position) WHERE account = 'Assets:Transfers:InTransit' GROUP BY 1` |
| `duplicate-plaid-ids.bql` | `plaid_id` values appearing on more than 2 postings. Every imported transaction here has two legs, so 2 is normal; a split transaction with three or more legs shows up even when it is not a duplicate. An id stored once as `plaid_id` and once as `plaid_id_match` on another transaction is not caught; confirm hits with a loader scan counting distinct transactions per id (`scripts/validate.py` does this). Only a header row = no duplicate found. |

If you rename the businesses, update the entity names in `business-totals.bql`.
`tests/test_template.py` runs every query and fails if one errors or returns nothing.
