# Beancount Operations & Reusable Patterns from Open-Source Accounting Packages

*Research brief. Primary sources checked December 22, 2026: the Beancount documentation site, the `beancount/beancount`, `beancount/fava`, `beancount/beangulp` and `hledgerorg/hledger` repositories (shallow clones of the default branches), the hledger manual and "Closing the year" page, ERPNext, Odoo, Actual Budget and Stripe documentation, and the public GitHub skill/MCP repositories named in section VI. Commands and error messages were also exercised locally on Beancount 3.2.3, beanquery 0.2.0 and Fava 1.31. This is operational guidance, not tax or legal advice.*

---

## I. Beancount Core (v2 / v3)

### 1. Versions and packaging
- Beancount **v3.0.0** was released on **June 16, 2024** (branch `v3`; `v2` frozen). The project's CHANGES file lists the companion PyPI packages released alongside it: **beangulp** (importers), **beanquery** (BQL / `bean-query`), **beanprice**, **beangrow**, and **beancount2ledger**. Source: [beancount/beancount CHANGES](https://github.com/beancount/beancount/blob/master/CHANGES), [Beancount v3 notes](https://beancount.github.io/docs/beancount_v3/).
- Current PyPI versions on Dec 22, 2026: beancount **3.2.3**, fava **1.31**, beangulp **0.2.0**, beanquery **0.2.0**.
- Practical consequence: on v3, `bean-query` comes from `beanquery` and importers from `beangulp`; installing `beancount` alone does not provide them. Pin all four in `requirements.txt`.

### 2. Validation: `bean-check`
- `bean-check` loads the root file and all includes, runs booking and plugins, and prints errors with file and line. Use it as a gate after every edit and import, and check its **exit code** (0 = clean, 1 = errors), not just the text.
- `--no-cache` avoids stale loader caches when diagnosing.
- Errors reproduced locally on 3.2.3 are catalogued in section VIII.

### 3. Balance assertions
- A `balance` directive is a **date assertion**: Beancount sorts entries and checks the balance **at the beginning of the assertion's date**, i.e. after all entries of the previous day. `2012-02-04 balance Assets:... 417.61 CAD` asserts the balance at the end of February 3. Source: [Balance Assertions in Beancount](https://beancount.github.io/docs/balance_assertions_in_beancount/).
- Therefore a month-end or statement-end assertion is dated **the day after** the period end.
- Assertions are **partial**: each checks one commodity only. Multi-commodity accounts need one assertion per commodity.
- Assertions are the mechanism that protects reconciled history: a later edit that disturbs an asserted balance fails `bean-check`.
- hledger differs: its `= AMOUNT` assertions are checked in date order too (unlike Ledger, which uses file order), and hledger's `recentassertions` check encourages an assertion within 7 days before each asserted account's latest posting. Sources: [hledger manual, Balance assertions](https://hledger.org/hledger.html#balance-assertions), [hledger check](https://hledger.org/hledger.html#check).

### 4. `pad` — and when not to use it
- `YYYY-MM-DD pad Account AccountPad` inserts a generated transaction for the difference needed to satisfy the **next** balance assertion on that account. Pads are meant for balance-sheet accounts, normally for opening balances against `Equity:Opening-Balances`. Source: [Beancount Language Syntax, Pad](https://beancount.github.io/docs/beancount_language_syntax/).
- An **unused** pad (no following assertion that needs it) is an error.
- **Do not** use `pad` to make a reconciliation pass: it hides exactly the missing or duplicated entry the assertion was meant to expose.

### 5. Documents and receipts
- `YYYY-MM-DD document Account "path"` attaches a file to an account. With `option "documents" "<dir>"`, files under a directory tree mirroring the account names and starting with `YYYY-MM-DD` become Document entries automatically. Source: [Beancount Language Syntax, Document](https://beancount.github.io/docs/beancount_language_syntax/).
- Fava: drag-and-drop onto an account stores the file in the documents folder; dropping onto a journal transaction stores it and inserts `document` metadata on that transaction. `plugin "fava.plugins.link_documents"` links entries carrying `document` metadata to Document entries; `plugin "fava.plugins.tag_discovered_documents"` tags auto-discovered documents `#discovered`. Source: [Fava help, features](https://github.com/beancount/fava/blob/main/src/fava/help/features.md).
- A `document` directive pointing at a missing file fails `bean-check` (`File does not exist`).

### 6. Metadata
- Metadata can be attached to any directive; keys must start with a lowercase letter and may contain letters, digits, dashes and underscores. bean-query and custom scripts can filter and group on metadata. Source: [Beancount Language Syntax, Metadata](https://beancount.github.io/docs/beancount_language_syntax/).
- Recommended stable keys for imported ledgers: a source id (`txn_id`, or a source-specific name such as `plaid_id`), a second id for merged transfer pairs, an `import_hash` when no native id exists, `receipt`/`document` paths, a `review` reason, `evidence`, `schedule_c_line` on category `open`s, and `vendor_1099` for contractor review.
- The beancount-io skill suite uses a portable `import-id: "<source>:<id>"` convention (`ofx:<FITID>`, `csv:sha256:<16-hex>`, processor ids such as `stripe:<id>`) so that the ledger itself is the dedupe database. Source: [bex-co/beancount-io beancount-import dedup.md](https://github.com/bex-co/beancount-io/blob/main/skills/beancount-import/references/dedup.md).

### 7. Plugins
Built-in plugins live in `beancount/plugins/`. Source: [plugin docs](https://github.com/beancount/beancount/blob/master/beancount/plugins/docs.md).

| Plugin | Effect | Operating note |
|---|---|---|
| `leafonly` | Error when a non-leaf (parent) account has postings | Good for charts with subaccounts such as `Other:Software` |
| `noduplicates` | Error on identical entries (hash excludes metadata) | Can flag legitimate identical same-day purchases; id-based dedupe is more precise for imports |
| `check_commodity` | Every commodity used must be declared | Pairs with a `commodity` directive for the operating currency |
| `implicit_prices` | Synthesizes price entries from priced postings | Useful for investments/FX |
| `nounused` | Warns about opened but unused accounts | Noisy while a chart is being built out |
| `auto_accounts` | Inserts missing `open`s automatically | Convenient for demos; hides typos, so avoid in production |
| `check_closing`, `sellgains`, `coherent_cost` | Lot/closing-trade checks | Investment accounts |
| `pedantic` | Meta-plugin enabling a strict suite | Trial before adopting |

### 8. BQL (`bean-query`)
- BQL is SQL-like over postings; `FROM`/`WHERE` filter entries, `OPEN ON`/`CLOSE ON` restrict periods. Source: [Beancount Query Language](https://beancount.github.io/docs/beancount_query_language/).
- Saved queries: `YYYY-MM-DD query "name" "SELECT ..."` stores a named query in the ledger; Fava can run it with `run name`. Source: [Beancount Language Syntax, Query](https://beancount.github.io/docs/beancount_language_syntax/).
- beanquery 0.2.0 specifics verified locally: `open_meta(account, 'key')` reads `open`-directive metadata (e.g. `schedule_c_line`); `entry_meta()`/`any_meta()` read transaction metadata; missing metadata must be tested with `IS NOT NULL` (`!= NULL` errors); negating an inventory (`-sum(position)`) errors, use `sum(number)` with `currency`; `COUNT(DISTINCT ...)` is not supported; each posting is a row, so counts are posting counts.

### 9. beangulp importers
- beangulp is the v3 importer framework, split out of core. It keeps the identify / extract / file phases and a regression-testing approach using real input files and expected outputs. Sources: [beancount/beangulp](https://github.com/beancount/beangulp), [Importing external data](https://beancount.github.io/docs/importing_external_data/).
- A custom importer (not beangulp) is fine if it provides the same guarantees: deterministic parsing, id-based dedupe, pending rows skipped, dry-run, and a `bean-check` gate with rollback.

### 10. Multi-entity layout
- A ledger can span many files joined by `include` (and globs such as `include "txns/*.beancount"`) from one root file. Source: [Split a Beancount ledger into multiple files](https://beancount.io/docs/Tips/multi-file-support).
- For several businesses under one owner, the practical pattern is **one root, one account tree per entity** (`Income:<Entity>:...`, `Expenses:<Entity>:...`), one file per year (or per entity per year), and ownership of bank/card accounts recorded as `open` metadata. Separate root files per entity fragment transfers between entities and shared accounts, and make one consolidated reconciliation harder.

---

## II. Fava and the Reporting Ecosystem

- **Fava** (MIT) is the web UI for Beancount: statements, journal, balances, a Query page that runs BQL and charts two-column results, and CSV export (xlsx/ods with `fava[excel]`). Source: [Fava help, features](https://github.com/beancount/fava/blob/main/src/fava/help/features.md).
- **Saved queries:** named `query` directives appear in Fava's query list.
- **Sidebar links:** `custom "fava-sidebar-link" "Title" "url"` adds shortcuts to filtered views. **Options:** `custom "fava-option" "<name>" "<value>"`. **Extensions:** `custom "fava-extension" "<module>"`.
- **Up-to-date indicators:** an `open` with `fava-uptodate-indication: TRUE` shows green when the account's last entry is a passing balance check, red when it failed, yellow when the last entry is not a balance check. This turns reconciliation status into a visual checklist.
- **Import UI:** Fava can drive beangulp importers via `import-config` / `import-dirs` options.
- **fava-dashboards** (MIT): custom dashboards defined in a `dashboards.tsx` file, enabled with `custom "fava-extension" "fava_dashboards"`; panels can run BQL/Python queries. Source: [andreasgerstmayr/fava-dashboards](https://github.com/andreasgerstmayr/fava-dashboards).
- **fava-review** (MIT): income-statement and balance-sheet views across a series of periods, useful for spotting trends and ingest mistakes. Its README lists `beancount <3, >=2.3.0`, so check v3 compatibility before relying on it. Source: [kubauk/fava-review](https://github.com/kubauk/fava-review).
- **fava-investor** (GPL-3.0): investment reports (allocation, tax-loss harvesting, cash drag); compatible with v2 and v3. Source: [redstreet/fava_investor](https://github.com/redstreet/fava_investor).
- **Static / redacted publishing:** Fava serves locally; for sharing, export query results to CSV and redact account identifiers, rather than exposing the live UI. Keep raw imports out of version control if they contain account data.

---

## III. Patterns Borrowed from hledger

hledger moved to the `hledgerorg/hledger` repository. Sources: [hledger manual](https://hledger.org/hledger.html), [Closing the year](https://hledger.org/closing-the-year.html), repository command docs `hledger/Hledger/Cli/Commands/Check.md` and `Close.md`.

1. **Layered checks.** Default checks: parseable, autobalanced, assertions, lots. Strict mode adds: balanced (no implicit commodity conversions), commodities declared, accounts declared. Optional checks include `ordereddates` (transactions in date order within each file — "a simple and effective error catcher"), `recentassertions`, `uniqueleafnames`, `tags`, `payees`, and custom `assert` rules such as "no asset account is ever negative". Beancount equivalents: explicit `open`s (declared accounts), `check_commodity`, `leafonly`, balance assertions, plus small scripts for ordered dates and standing rules.
2. **Import is validated before writing.** `hledger import` checks that the journal will still be readable with the new transactions (assertions included) and imports nothing on failure; `--dry-run` does the same check.
3. **Deterministic CSV rules.** hledger `.rules` files map CSV fields to journal fields; `if` blocks apply rules conditionally (whole-record or field matchers, case-insensitive regex), with `skip`, `end` and `merge`. Ordered, first-applicable rules make categorization reproducible and reviewable in Git.
4. **Year-end close.** `hledger close --clopen` emits closing and opening balance transactions for a new file; `--retain` moves revenues and expenses to equity. Closing is optional; many users keep one file per year included from a main file. In Beancount, balances carry forward automatically, so year files plus includes achieve the same organization without closing entries.
5. **Assertion generation.** `hledger close --assert` prints balance assertions for current balances — a convenient habit to copy by writing next-day `balance` directives after each statement reconciliation.
6. **Multi-period comparison.** hledger's `-M`/`-Y` period columns are the model for month-by-month comparison tables; in Beancount, `GROUP BY year, month` or fava-review gives the same view.

---

## IV. Patterns Borrowed from Other Open-Source Accounting Packages

| Source | Pattern | Beancount adaptation |
|---|---|---|
| **ERPNext** "Freeze Accounting Entries" | "Accounts Frozen Till Date": ordinary users cannot create or change entries on or before a cut-off; exceptions limited to a named role and reviewed afterwards. Used for month-end closes and audited periods. [docs](https://docs.frappe.io/erpnext/freeze-accounting-entries) | A period-lock date recorded by an annotated Git tag (e.g. `closed-YYYY-MM`) plus a check that no entry dated on or before the lock changed since the tag |
| **Odoo** year-end closing | Checklist: all bank accounts reconciled to statement balances; suspense accounts closed; set a lock date to the last day of the closed fiscal year. [docs](https://www.odoo.com/documentation/18.0/applications/finance/accounting/reporting/year_end.html) | Monthly/year-end close checklist ending in next-day `balance` assertions and a lock tag |
| **Actual Budget** reconciliation | Mark transactions cleared against the statement; the tool shows the difference; finishing reconciliation locks the cleared transactions. [docs](https://actualbudget.org/docs/accounts/reconciliation) | Beancount's `*` cleared flag plus a statement-dated `balance` assertion; the lock is the Git tag |
| **GnuCash** reconciliation | Reconcile an account against a statement ending balance | Same statement-balance assertion discipline |
| **Stripe** bank reconciliation | Match processor payouts to bank deposits [docs](https://docs.stripe.com/bank-reconciliation) | Processor clearing account: sales gross to income, fees to expense, net to clearing; payout clears to bank |
| **Bigcapital** and similar SMB apps | Period locking, clearing/suspense accounts, accountant exports | Same ideas as above; no Bigcapital-specific lock documentation was verified for this brief |

Additional operating idioms worth adopting:

- **Clearing/suspense accounts** for transfers in transit and processor balances; they must be zero or explained at each close.
- **Vendor 1099 tagging:** mark contractor payees (`vendor_1099`) and scan `ContractLabor` totals per payee at year end against the threshold for that tax year.
- **Recurring templates:** accruals, prepaids and recurring charges kept as commented templates and reversed the next period when the entity uses accrual accounting.
- **Bank-rule priority engine:** exact source id → transfer match → vendor + source account → vendor regex → ledger-history suggestion → review queue. Deterministic rules first, AI suggestions only as review proposals.
- **CPA export bundle:** per-entity P&L, Schedule C line summary, balance sheet, journal, reconciliation summary, open items, 1099 list, and Git history/tags.

---

## V. Categorization and Review Discipline (from AI skill suites)

From the beancount-io suite ([categorization.md](https://github.com/bex-co/beancount-io/blob/main/skills/beancount-import/references/categorization.md)):

- Suggest categories from the **ledger's own history** (same payee's prior counter-accounts), with confidence levels and a cited reason for each suggestion.
- **Only propose accounts that are already open**; otherwise use `Expenses:Uncategorized`, visibly flagged.
- Direction sanity check: inflows categorized as expenses, or outflows as income, are suspect (refunds excepted).
- Transfers: warn that the mirrored row in the other account's later import will look like a duplicate; skip it there.

From the same suite's close skill ([beancount-close](https://github.com/bex-co/beancount-io/blob/main/skills/beancount-close/SKILL.md)): reconcile each active account, label each **tied / partial / partly covered / unverified / blocked**, check that each tied account has a period-end assertion dated on or after the day after period end, flag recurring charges missing this period as findings (never auto-create them), list `!` entries, and make one confirmed close commit whose message is the audit record.

---

## VI. Existing GitHub Beancount & AI Accounting Skills (inspected Dec 22, 2026)

| Repository | License | What it contains | Worth adopting |
|---|---|---|---|
| [bex-co/beancount-io](https://github.com/bex-co/beancount-io/tree/main/skills) `skills/` | MIT (skills MIT-0) | 17 `beancount-*` skills: init, add, import, importer-author, reconcile, close, accruals, invoices, report-pack, roll-forward, ask, migrate, etc. | `import-id` dedupe convention; history-based categorization with confidence and reasons; reconciliation diff classes (matched, missing-in-ledger, missing-on-statement, duplicate, ambiguous, amount-mismatch, date-drift); processor clearing and payout-tie checks; close status labels and day-after assertion rule; "propose, confirm, then write"; never push |
| [zph/beancount-skill](https://github.com/zph/beancount-skill) | GPL-3.0 | Personal-finance advisor skill with syntax, BQL, Fava and dashboards references and an analysis script | Reference material for BQL/Fava syntax; little operating discipline |
| [cynco-labs/ai-accounting-skills](https://github.com/cynco-labs/ai-accounting-skills) | MIT | Engagement-style skills (intake, post, validate-beancount, export, auditor pack); MPERS framing | `bean-check` PASS/FAIL gate before Fava or handoff; validation reported explicitly; engagement/CPA-pack framing |
| [mekanics/mcp-beancount](https://github.com/mekanics/mcp-beancount) | none stated | Read-only MCP server: net worth, balances, income statement, transactions, prices, raw BQL; optional account allowlist | Read-only access pattern and account allowlisting for shared/agent access |
| [barcia/beancount-mcp](https://github.com/barcia/beancount-mcp) | GPL-3.0 | MCP server with query, reports, period comparison, validation, and `add_transaction` (writes) | Period-comparison reports; write tools need confirmation and a `bean-check` gate |
| [beancount/beancount](https://github.com/beancount/beancount), [beancount/fava](https://github.com/beancount/fava) | GPL-2.0 / MIT | Core and UI | Plugins, assertions, documents, saved queries |
| [hledgerorg/hledger](https://github.com/hledgerorg/hledger) | GPL-3.0 | hledger | Check layers, rules, close, import validation |

---

## VII. Recommended Operating Loop

1. Clean Git tree; `bean-check` passes.
2. Stage raw downloads; drop pending rows; confirm sign conventions.
3. Dry run; review counts.
4. Dedupe on stable ids (ledger is the dedupe store); suspected duplicates go to review.
5. Categorize by rule priority; everything uncertain gets a review marker.
6. Write; `bean-check`; read `git diff` for modified existing entries.
7. Reconcile to statements with next-day `balance` assertions; never pad gaps.
8. Commit; at close, tag the period and lock it.

---

## VIII. `bean-check` Error Catalogue (reproduced on Beancount 3.2.3)

| Error | Trigger |
|---|---|
| `Transaction does not balance: (-1.00 USD)` | Legs off by 1.00 |
| `Invalid reference to unknown account 'X'` | Posting to an unopened account |
| `Invalid reference to inactive account 'X'` | Entry before `open` or after `close` |
| `Balance failed for 'X': expected A != accumulated B (D too much/little)` | Assertion mismatch, including an assertion dated on the day being asserted |
| `Unused Pad entry` | `pad` not consumed by a later assertion |
| `Duplicate open directive for X` | Same account opened twice |
| `Invalid currency X for account 'Y'` | Currency not declared on the `open` |
| `You may not have more than one auto-posting per currency` | Two legs without amounts |
| `syntax error, unexpected ...` / `Invalid token` | Malformed line, unquoted strings, uppercase metadata key |
| `ValueError: day is out of range for month` | Impossible date |
| `File glob "x" does not match any files` | Missing include |
| `File does not exist: "..."` | `document` pointing at a missing file |
| `Non-leaf account 'X' has postings on it` | `leafonly` enabled |
| `Duplicate entry: ...` | `noduplicates` enabled |

---

## IX. Optional: Operational Upgrades for a Multi-Entity Plaid + CSV + Git Ledger

A generic health checklist for such a ledger (Beancount 3.x, beanquery, optional Fava; account chart generated from a YAML chart; importer for aggregator or CSV exports; per-year transaction files; Git history):

**Good baseline to confirm**
- Chart of accounts generated from a single chart file, with `schedule_c_line` metadata on each business category and per-entity income/expense trees.
- Importer dedupes on the aggregator transaction id (including the second id of merged transfers), skips pending and zero-amount rows, matches transfer pairs within a date window, writes via temp files, runs `bean-check`, and rolls back on failure; `--dry-run` supported.
- Review discipline: `review:` metadata reasons, `#transfer-review` tags, and a generated unmatched-transfer review list; a transfer clearing account exists.
- Importer tests with synthetic fixtures; raw imports gitignored; regular backups.

**Gaps and quick wins (in priority order)**
1. **Missing `balance` assertions.** Add next-day statement assertions per bank/card account at each month end; add `fava-uptodate-indication: TRUE` to those `open`s.
2. **Clearing account not at zero.** If the transfer-in-transit account carries a nonzero balance, list its items at each close and resolve or explain them.
3. **Review backlog.** If entries sit in uncategorized accounts or carry `review:` guesses, work the review queue with the BQL recipes before any tax use.
4. **Importer rewrites and re-sorts year files** and notes that hand comments may not be preserved. Review `git diff` for changes to existing entries after every import; consider append-only writes or preserving non-transaction lines.
5. **Validation plugins:** trial `leafonly` and `check_commodity`; avoid `auto_accounts`.
6. **Period lock:** tag each closed month and check that closed-period entries are unchanged.
7. **Receipts:** adopt a `documents/` tree and `receipt`/`document` metadata plus Fava `link_documents`.
8. **Saved queries:** store the review-queue, clearing, Schedule C line and duplicate-id queries as `.bql` files or `query` directives. Note that `open_meta()` works in beanquery 0.2.0, so Schedule C line rollups can be done directly in BQL.
9. **Duplicate-id audit:** a loader-based check counting distinct transactions per source id (BQL counts postings), confirming no id is present in more than one transaction.
10. **Placeholder entity trees**, if any, should be resolved by the owner before year end so reports are per real business.

---

## X. Sources

- Beancount documentation: https://beancount.github.io/docs/ (language syntax, balance assertions, query language, v3 notes)
- beancount/beancount: https://github.com/beancount/beancount (CHANGES, plugins/docs.md)
- beancount/beangulp: https://github.com/beancount/beangulp
- beancount/fava help: https://github.com/beancount/fava/tree/main/src/fava/help
- hledger: https://hledger.org/hledger.html, https://hledger.org/closing-the-year.html, https://github.com/hledgerorg/hledger
- ERPNext freeze: https://docs.frappe.io/erpnext/freeze-accounting-entries
- Odoo year-end closing: https://www.odoo.com/documentation/18.0/applications/finance/accounting/reporting/year_end.html
- Actual Budget reconciliation: https://actualbudget.org/docs/accounts/reconciliation
- Stripe bank reconciliation: https://docs.stripe.com/bank-reconciliation
- Fava extensions: https://github.com/andreasgerstmayr/fava-dashboards, https://github.com/kubauk/fava-review, https://github.com/redstreet/fava_investor
- Skills/MCP: https://github.com/bex-co/beancount-io/tree/main/skills, https://github.com/zph/beancount-skill, https://github.com/cynco-labs/ai-accounting-skills, https://github.com/mekanics/mcp-beancount, https://github.com/barcia/beancount-mcp
- Multi-file layout: https://beancount.io/docs/Tips/multi-file-support
