# accounting-skills

Agent skills, primary-source research briefs, and a replicable multi-entity [Beancount](https://beancount.github.io/) starter ledger for Massachusetts LLC formation and operations, Massachusetts and US Federal small-business accounting and taxes, and operating a Beancount plain-text ledger, plus preparing and improving the odds of small-business and startup loans.

Each skill is a self-contained `SKILL.md` (YAML front matter with `name` and `description`, followed by Markdown instructions) that an AI agent can load when a matching task comes up. Each research brief records the sources behind the matching skill, checked on December 22, 2026. The skills were updated with additional verified findings on December 23, 2026, and the small-business-loan skill again on December 24, 2026. The starter ledger and replication guide show how the pieces fit together in a working setup.

> **Disclaimer:** These materials are general information and operational guidance. They are **not legal, tax, or accounting advice**. Fees, thresholds, and rules change; re-check the linked official sources (IRS, Massachusetts Secretary of the Commonwealth, Mass.gov, Massachusetts DOR) before relying on any figure, and consult a licensed attorney or CPA for decisions about a specific situation.

## Start here: replicate the accounting setup

- **[beancount-template/](beancount-template/)**: a complete, working multi-entity Beancount v3 starter ledger. It has one account tree per business (`AcmeConsulting`, `NorthsideClub`) plus `Personal`, Schedule C line metadata on every business account, an `Assets:Transfers:InTransit` clearing account, a synthetic sample year, saved BQL queries, a CSV/Plaid importer with `plaid_id` dedupe and transfer matching, validation and Schedule C total scripts, date-scoped categorization rules with fixed-amount splits and business-confidence metadata, transfer rules, an encrypted backup script template, and a pytest suite. Clone it, install `requirements.txt`, and run `bean-check`, `bean-query`, `fava` or `pytest` right away. All names, accounts, ids and amounts in it are synthetic.
- **[docs/replication-guide.md](docs/replication-guide.md)**: step-by-step instructions to rebuild the whole AI-assisted plain-text accounting stack: installing Beancount 3, beanquery and Fava; copying the template; defining entities and Schedule C metadata; wiring bank feeds with `plaid_id` dedupe; the rules and review-backlog workflow; clearing accounts; reports; checks and close; nightly encrypted backups; and installing the skills below.

## Contents

| Topic | Skill | Research brief |
|---|---|---|
| Massachusetts LLC formation, maintenance, and moving a sole-proprietor DBA into an LLC | [skills/ma-llc-formation-ops/SKILL.md](skills/ma-llc-formation-ops/SKILL.md) | [research/ma-llc-formation-ops.md](research/ma-llc-formation-ops.md) |
| Massachusetts & US Federal small-business bookkeeping and taxes (2026/2027) | [skills/ma-us-accounting-taxes/SKILL.md](skills/ma-us-accounting-taxes/SKILL.md) | [research/ma-us-accounting-and-oss.md](research/ma-us-accounting-and-oss.md) |
| Beancount ledger operations, with patterns from Beancount, Fava, hledger, and other open-source accounting packages | [skills/beancount-operations/SKILL.md](skills/beancount-operations/SKILL.md) | [research/beancount-operations-and-oss-patterns.md](research/beancount-operations-and-oss-patterns.md) |
| Small-business and startup loans: lender fit, underwriting, documenting owner investment and execution, application package, and Massachusetts lenders | [skills/small-business-loan/SKILL.md](skills/small-business-loan/SKILL.md) | Sources are listed in the skill itself (section 13) |

| Setup | What it contains |
|---|---|
| Replicable starter ledger | [beancount-template/](beancount-template/) ([README](beancount-template/README.md)) |
| Replication guide | [docs/replication-guide.md](docs/replication-guide.md) |

### Skills

- **ma-llc-formation-ops**: forming a Massachusetts LLC (name check, resident agent, Certificate of Organization, EIN, operating agreement, FinCEN BOI status), annual reports (anniversary of the filing date, including with a delayed effective date), DBA rules for trade names, tax classification, liability hygiene and single-member charging-order limits, optional operating agreement clauses for open-source or community projects, public investor pages under SEC Rule 506(c), lifecycle filings, and a sole-proprietor-DBA-to-LLC cutover checklist.
- **ma-us-accounting-taxes**: bookkeeping and chart-of-accounts hygiene, monthly close, federal and Massachusetts tax checklists for sole proprietors, DBAs, and LLCs (1099s and 2026 thresholds, contributor grants and contractor classification, converted equipment basis, estimated taxes, SE tax, QBI, sales/use tax on software, PFML), and quarterly and year-end CPA packets.
- **beancount-operations**: guardrails for editing a ledger, multi-entity account structure and Schedule C metadata, a safe import, dedupe, categorize, reconcile, and commit loop, tested BQL recipes and a beanquery leading-comment quirk, monthly and year-end close with period locks, and common `bean-check` errors.
- **small-business-loan**: product fit and eligibility for SBA Microloans, 7(a)/7(a) Small/SBA Express, CA SBLCs, CDFIs, credit unions, Kiva 0% loans, and lines of credit; what underwriters look at; lender sequencing; documenting founder skin-in-the-game (including as a percentage of income) and execution velocity; personal financial statement, outside-income documentation, and narrative framing; the application package; tiered requests; offer comparison; rejection red flags; and Massachusetts-specific lenders and free advising.

### Research briefs

- **research/ma-llc-formation-ops.md**: verified Massachusetts LLC fees, deadlines, and rules with official links, plus a survey of existing GitHub LLC/formation skills.
- **research/ma-us-accounting-and-oss.md**: bookkeeping best practices, verified 2026/2027 federal and Massachusetts tax figures, a survey of existing accounting/tax AI skills, and a comparison of open-source accounting packages.
- **research/beancount-operations-and-oss-patterns.md**: Beancount, Fava, and hledger mechanics, reusable patterns from other open-source accounting tools and AI skill suites, a `bean-check` error catalogue, and an operational checklist for multi-entity ledgers.

## Usage

1. Copy a skill folder (for example `skills/beancount-operations/`) into the skills directory your agent reads (many agents use a `skills/<name>/SKILL.md` layout), or point the agent at the file directly.
2. The agent should load the skill when the task matches the skill's `description`, and consult the matching research brief for sources and detail.
3. To start a ledger, copy `beancount-template/` and follow `docs/replication-guide.md`.
4. Adapt account names, entity names, and file layout to your own ledger or business; the skills describe generic conventions rather than any particular setup.
5. Before acting on a fee, threshold, or deadline, have the agent re-verify it on the official source and state the date checked.

The Beancount template also supports owner-transfer rules that require the
owner's name or a matching outflow, manual-review flags, and per-account opening
dates with generated comments. See
[the template documentation](beancount-template/README.md#owner-transfers-manual-review-and-manual-processor-statements).

## Repository layout

```text
README.md                          this file
LICENSE                            MIT
skills/
  beancount-operations/SKILL.md
  ma-llc-formation-ops/SKILL.md
  ma-us-accounting-taxes/SKILL.md
  small-business-loan/SKILL.md
research/                          source briefs behind the skills
  beancount-operations-and-oss-patterns.md
  ma-llc-formation-ops.md
  ma-us-accounting-and-oss.md
docs/
  replication-guide.md             step-by-step setup of the whole stack
beancount-template/                synthetic multi-entity starter ledger
  README.md
  main.beancount                   root file (includes, plugins)
  commodities.beancount
  chart.yaml                       source of truth for accounts and businesses
  accounts.beancount               generated from chart.yaml
  accounts-map.yaml                source account -> Beancount account mapping
  transactions/2026-sample.beancount
  prices/prices.beancount
  rules/                           categorization and transfer rules (+ .example copies)
  queries/                         saved BQL queries and their README
  scripts/                         import_plaid.py, gen-accounts.py, business_totals.py,
                                   validate.py, backup.sh
  imports/plaid/examples/          synthetic CSVs for trying the importer
  tests/                           pytest suite and synthetic fixtures
  justfile, requirements.txt
```

## License

[MIT](LICENSE)
