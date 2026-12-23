# accounting-skills

Agent skills and primary-source research briefs for Massachusetts LLC formation and operations, Massachusetts and US Federal small-business accounting and taxes, and operating a Beancount plain-text ledger.

Each skill is a self-contained `SKILL.md` (YAML front matter with `name` and `description`, followed by Markdown instructions) that an AI agent can load when a matching task comes up. Each research brief records the sources behind the matching skill, checked on December 22, 2026.

> **Disclaimer:** These materials are general information and operational guidance. They are **not legal, tax, or accounting advice**. Fees, thresholds, and rules change; re-check the linked official sources (IRS, Massachusetts Secretary of the Commonwealth, Mass.gov, Massachusetts DOR) before relying on any figure, and consult a licensed attorney or CPA for decisions about a specific situation.

## Contents

| Topic | Skill | Research brief |
|---|---|---|
| Massachusetts LLC formation, maintenance, and moving a sole-proprietor DBA into an LLC | [skills/ma-llc-formation-ops/SKILL.md](skills/ma-llc-formation-ops/SKILL.md) | [research/ma-llc-formation-ops.md](research/ma-llc-formation-ops.md) |
| Massachusetts & US Federal small-business bookkeeping and taxes (2026/2027) | [skills/ma-us-accounting-taxes/SKILL.md](skills/ma-us-accounting-taxes/SKILL.md) | [research/ma-us-accounting-and-oss.md](research/ma-us-accounting-and-oss.md) |
| Beancount ledger operations, with patterns from Beancount, Fava, hledger, and other open-source accounting packages | [skills/beancount-operations/SKILL.md](skills/beancount-operations/SKILL.md) | [research/beancount-operations-and-oss-patterns.md](research/beancount-operations-and-oss-patterns.md) |

### Skills

- **ma-llc-formation-ops**: forming a Massachusetts LLC (name check, resident agent, Certificate of Organization, EIN, operating agreement, FinCEN BOI status), annual reports, tax classification, liability hygiene, lifecycle filings, and a sole-proprietor-DBA-to-LLC cutover checklist.
- **ma-us-accounting-taxes**: bookkeeping and chart-of-accounts hygiene, monthly close, federal and Massachusetts tax checklists for sole proprietors, DBAs, and LLCs (1099s, estimated taxes, SE tax, QBI, sales/use tax on software, PFML), and quarterly and year-end CPA packets.
- **beancount-operations**: guardrails for editing a ledger, multi-entity account structure and Schedule C metadata, a safe import, dedupe, categorize, reconcile, and commit loop, tested BQL recipes, monthly and year-end close with period locks, and common `bean-check` errors.

### Research briefs

- **research/ma-llc-formation-ops.md**: verified Massachusetts LLC fees, deadlines, and rules with official links, plus a survey of existing GitHub LLC/formation skills.
- **research/ma-us-accounting-and-oss.md**: bookkeeping best practices, verified 2026/2027 federal and Massachusetts tax figures, a survey of existing accounting/tax AI skills, and a comparison of open-source accounting packages.
- **research/beancount-operations-and-oss-patterns.md**: Beancount, Fava, and hledger mechanics, reusable patterns from other open-source accounting tools and AI skill suites, a `bean-check` error catalogue, and an operational checklist for multi-entity ledgers.

## Usage

1. Copy a skill folder (for example `skills/beancount-operations/`) into the skills directory your agent reads (many agents use a `skills/<name>/SKILL.md` layout), or point the agent at the file directly.
2. The agent should load the skill when the task matches the skill's `description`, and consult the matching research brief for sources and detail.
3. Adapt account names, entity names, and file layout to your own ledger or business; the skills describe generic conventions rather than any particular setup.
4. Before acting on a fee, threshold, or deadline, have the agent re-verify it on the official source and state the date checked.

## License

[MIT](LICENSE)
