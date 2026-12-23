# Massachusetts & US Federal Small-Business Accounting, Tax Best Practices, AI Skills & Open-Source Accounting Packages (2026/2027)

*Verified against official IRS.gov, Mass.gov, and live GitHub repositories as of December 22, 2026. This brief is operational accounting and tax-prep guidance, not legal or CPA advice.*

---

## I. Bookkeeping & Chart of Accounts Best Practices

### 1. Cash vs. Accrual & Double-Entry Discipline
- **Accounting method:** Most sole proprietors, DBAs, and small single-member LLCs use the **cash method** (income recorded when received, expenses when paid), which aligns naturally with bank/card feeds and Schedule C. Businesses carrying inventory (above small-business exceptions) or seeking outside investors/lenders often use **accrual**.
- **Double-entry rigor:** Every transaction must balance (`Assets = Liabilities + Equity + Income - Expenses`). Avoid single-entry spreadsheets; double-entry catches missing transfers, duplicated income, and misclassified credit card payments immediately.
- **Zero commingling:** Maintain a dedicated business checking account and business credit card per entity/DBA. Never pay personal expenses from business accounts or vice versa. If an occasional mix occurs, book it explicitly as `Equity:Owner-Draws` or `Equity:Owner-Contributions` — never as an operating expense or business revenue.
- **Owner draws & contributions are NOT P&L items:** For sole proprietors and single-member LLCs (disregarded entities), taking money out of the business is an **Owner Draw** (Equity), not a deductible wage or expense. Putting personal cash in is an **Owner Contribution** (Equity), not taxable revenue.
- **Chart of Accounts mapped to Schedule C:** Design expense accounts so every leaf maps 1-to-1 to an IRS Schedule C (Form 1040) line item (e.g., Advertising Line 8, Car & Truck Line 9, Contract Labor Line 11, Insurance Line 15, Legal & Professional Line 17, Office Expense Line 18, Rent/Lease Line 20, Supplies Line 22, Taxes & Licenses Line 23, Travel Line 24a, Deductible Meals Line 24b [50%], Utilities Line 25, Other Expenses Line 27a such as Software/SaaS and Bank Fees).
- **Monthly close & reconciliation:** Reconcile every bank, credit card, payment processor (Stripe/PayPal/Square), and loan account against monthly statements. Clear suspense/uncategorized accounts to `$0.00` monthly, verify inter-account transfers net to zero, and review an updated P&L + Balance Sheet + estimated tax reserve.

### 2. Recordkeeping & Document Retention (IRS Pub 583)
Primary sources:
- [IRS Recordkeeping](https://www.irs.gov/businesses/small-businesses-self-employed/recordkeeping)
- [IRS: How Long Should I Keep Records?](https://www.irs.gov/businesses/small-businesses-self-employed/how-long-should-i-keep-records)
- [About IRS Publication 583](https://www.irs.gov/forms-pubs/about-publication-583)

| Record Category | Minimum Retention Period | Notes |
|---|---|---|
| General income, receipts, bank/card statements, ledgers | **3 years** | From filing date (or due date if filed early) |
| Employment / payroll tax records | **4 years** | After tax becomes due or is paid, whichever is later |
| Underreported gross income (>25% omission) | **6 years** | Safe practice: retain core tax files for 6–7 years |
| Worthless securities or bad debt loss claims | **7 years** | Required for loss substantiation |
| Asset/property purchase & depreciation records | **Life of asset + 3 years** | Needed to substantiate basis upon sale/disposal |
| Unfiled or fraudulent returns | **Indefinitely** | Also keep filed tax returns and W-9s permanently |

- **Receipt substantiation:** Bank/credit card statements alone do not prove business purpose. Retain itemized receipts/invoices showing **vendor, date, amount, items purchased, and business purpose** (plus attendees/topic for business meals). Digital PDFs/scans are fully accepted by the IRS if legible and backed up.

---

## II. US Federal Small-Business Taxes (Verified for 2026/2027)

### 1. Core Filings & Entity Defaults
- **Sole Proprietorship / Single-Member LLC (disregarded entity):** Report profit/loss on **Schedule C (Form 1040)** (one Schedule C per distinct business/DBA) and self-employment tax on **Schedule SE (Form 1040)**.
- **Multi-Member LLC (default partnership):** Files **Form 1065** (due March 15) and issues **Schedule K-1** to members.
- **Optional Corporate Elections:** LLCs may elect S-Corp status (**Form 2553** -> **Form 1120-S**, reasonable W-2 salary required) or C-Corp status (**Form 8832** -> **Form 1120**).

### 2. Verified 2026 Federal Tax Figures & Rules

| Topic | 2026 Verified Rule / Figure | Primary Source |
|---|---|---|
| **Self-Employment Tax (Schedule SE)** | **15.3%** total (**12.4%** Social Security + **2.9%** Medicare) on **92.35%** of net Schedule C earnings (if net SE earnings >= **$400**). **2026 Social Security wage base: $184,500.** Additional **0.9%** Medicare surtax above $200k single / $250k MFJ. **50% of SE tax** is deductible above-the-line on Form 1040 Schedule 1. | [IRS Self-Employment Tax](https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes) |
| **QBI Deduction (IRC § 199A)** | **Active & permanent for 2026+** (did not expire after 2025). Up to **20%** of Qualified Business Income (Form 8995 / 8995-A), subject to taxable-income/SSTB/W-2 wage limits, plus a new **Minimum Deduction for Active Qualified Business Income (MDA-QBI)** for tax years beginning after 2025. | [IRS QBI Deduction](https://www.irs.gov/newsroom/qualified-business-income-deduction) |
| **Quarterly Estimated Taxes (Form 1040-ES)** | Required if expecting to owe **$1,000+** at filing. **Safe harbor:** pay >= **90%** of current-year tax OR **100%** of prior-year tax (**110%** if prior-year AGI > **$150,000**; $75,000 MFS). **2026/2027 due dates:** Apr 15, 2026; Jun 15, 2026; Sep 15, 2026; Jan 15, 2027. | [IRS Estimated Taxes](https://www.irs.gov/businesses/small-businesses-self-employed/estimated-taxes), [IRS Estimated Tax FAQs](https://www.irs.gov/faqs/estimated-tax), [Topic 306](https://www.irs.gov/taxtopics/tc306) |
| **Form 1099-NEC / W-9** | **Major 2026 change:** Reporting threshold for payments made **in 2026** increased from $600 to **$2,000** (inflation-adjusted after 2026; 2025 payments filed in Jan 2026 still used $600). Collect **Form W-9** before paying contractors (else 24% backup withholding). Due **Jan 31**. Mandatory e-file (IRIS/FIRE) if filing **>= 10** aggregate information returns. | [IRS: Am I Required to File Form 1099?](https://www.irs.gov/businesses/small-businesses-self-employed/am-i-required-to-file-a-form-1099-or-other-information-return), [2026 Form 1099-MISC/NEC Instructions](https://www.irs.gov/instructions/i1099mec) |
| **Form 1099-K (TPSOs)** | Federal reporting threshold is **> $20,000 AND > 200 transactions** (payment apps / marketplaces). All business income remains taxable even without a 1099-K. | [IRS: Understanding Form 1099-K](https://www.irs.gov/businesses/understanding-your-form-1099-k) |
| **2026 Standard Mileage Rate** | **Mid-year split in 2026:** **72.5¢/mile** for **Jan 1 – Jun 30, 2026** (IR-2025-128) and **76.0¢/mile** for **Jul 1 – Dec 31, 2026** (IR-2026-29). Requires contemporaneous mileage log (date, destination, purpose, miles). | [IRS Standard Mileage Rates](https://www.irs.gov/tax-professionals/standard-mileage-rates) |
| **Home Office Deduction** | Space must be used **regularly and exclusively** for business. **Simplified option:** **$5/sq ft** up to **300 sq ft** (**$1,500** max/yr, no depreciation recapture). **Actual method:** **Form 8829** (business % of rent/mortgage interest, utilities, insurance, repairs, depreciation). | [IRS Simplified Home Office](https://www.irs.gov/businesses/small-businesses-self-employed/simplified-option-for-home-office-deduction), [Form 8829](https://www.irs.gov/forms-pubs/about-form-8829) |
| **2026 SEP-IRA Limit** | Up to 25% of compensation (effectively 20% of net SE earnings after 1/2 SE tax deduction), max **$72,000** for 2026 (max compensation **$360,000**). | [IRS COLA Increases (IR-2025-111)](https://www.irs.gov/retirement-plans/cola-increases-for-dollar-limitations-on-benefits-and-contributions) |
| **2026 Solo 401(k) Limit** | Employee elective deferral: **$24,500** (2026). Combined employee + employer limit: **$72,000** (under 50). Catch-up age 50+: **+$8,000** ($80,000 total); enhanced SECURE 2.0 catch-up age 60–63: **+$11,250** ($83,250 total). | [IRS 401(k) Contribution Limits](https://www.irs.gov/retirement-plans/plan-participant-employee/retirement-topics-401k-and-profit-sharing-plan-contribution-limits) |

### 3. Audit-Readiness & Common Schedule C Red Flags
- **Repeated Schedule C losses (Hobby Loss Rule, IRC § 183):** Persistent losses (e.g., failing the 3-of-5-years profit presumption) without documented profit motive draw scrutiny.
- **100% business vehicle use** without a second personal vehicle or contemporaneous mileage log.
- **Round-number estimates** across expense categories instead of reconciled actuals.
- **Excessive meals/travel** relative to gross receipts, or deducting personal living expenses / owner draws.
- **1099-NEC / 1099-K mismatch:** Reporting less gross receipts on Schedule C than the sum of Forms 1099-NEC and 1099-K reported to the IRS.

---

## III. Massachusetts Small-Business Taxes (Verified for 2026/2027)

| Topic | 2026 Verified MA Rule / Figure | Primary Source |
|---|---|---|
| **MA Form 1 & MA Schedule C** | Anyone filing federal Schedule C must file **Massachusetts Schedule C** with **MA Form 1** (one per business). MA accepts the federal **$5/sq ft (max $1,500)** simplified home office deduction. | [MA Schedule C Reporting](https://www.mass.gov/info-details/massachusetts-schedule-c-reporting) |
| **MA Income Tax Rate & 4% Fair Share Surtax** | **5.00%** flat rate on business/ordinary income and long-term capital gains (**8.5%** on short-term capital gains). Additional **4% surtax** on MA taxable income over **$1,107,750 for tax year 2026** (up from $1,083,150 in 2025). Married couples filing MFJ federally must file jointly in MA. | [MA Tax Rates](https://www.mass.gov/info-details/tax-rates), [MA 4% Surtax](https://www.mass.gov/info-details/massachusetts-4-surtax-on-taxable-income) |
| **MA vs. Federal Conformity** | MA personal income tax generally conforms to IRC as of Jan 1, 2024 (with specific current-IRC exceptions). **Key divergences:** MA does **NOT** allow the federal **§ 199A QBI deduction**, does **NOT** allow federal **bonus depreciation** (§ 168(k)), and does **NOT** allow Traditional IRA deductions. | [Differences Between MA & Federal Tax Law](https://www.mass.gov/info-details/differences-between-ma-and-federal-tax-law-for-personal-income) |
| **MA Quarterly Estimated Taxes (Form 1-ES)** | Required if expected MA tax due not subject to withholding exceeds **$400**. Pay online via **MassTaxConnect**. **Safe harbor:** >= **80%** of current-year MA tax (or 100% of prior-year MA tax). **2026/2027 due dates:** Apr 15, 2026; **Jun 16, 2026**; Sep 15, 2026; Jan 15, 2027. | [MA Personal Income Estimated Tax](https://www.mass.gov/info-details/personal-income-and-fiduciary-estimated-tax-payments) |
| **MA Sales & Use Tax (6.25%) — SaaS & Software Trap** | **6.25%** on tangible personal property and telecommunications. Under **830 CMR 64H.1.3**, **prewritten ("canned") software AND remotely accessed prewritten software (SaaS)** are taxable at **6.25%** in MA regardless of delivery method. Pure **custom software** and professional consulting services are generally **exempt** when separately stated on invoices. Out-of-state purchases of taxable software/equipment without MA sales tax trigger **6.25% MA use tax**. | [MA Sales & Use Tax Guide](https://www.mass.gov/guides/sales-and-use-tax), [830 CMR 64H.1.3 Fact Sheet](https://www.mass.gov/regulations/830-CMR-64h13-reg-fact-sheet) |
| **MA Meals Tax** | **6.25%** state + optional **0.75%** local option (**7.00%** in adopting municipalities) on restaurant/catered meals. | [MA Sales Tax on Meals Guide](https://www.mass.gov/guides/sales-tax-on-meals) |
| **MA 1099-NEC & 1099-K Filing (CRITICAL TRAP)** | **MA does NOT accept IRS CF/SF as a substitute:** annual 1099 reports must be filed **directly with MA DOR via MassTaxConnect** (e-file required if >= 50 forms; paper allowed if < 50). **1099-NEC and 1099-K are due Jan 31.** **MA Form 1099-K threshold remains $600** (unlike the federal $20k/200-txn threshold). | [MA Form 1099 Filing Requirements](https://www.mass.gov/info-details/form-1099-filing-requirements) |
| **MA PFML (Paid Family & Medical Leave)** | **Self-employed:** exempt by default, may voluntarily **opt in** at **0.88%** for both **2026 and 2027** (capped at Social Security wage base = $184,500 in 2026; 3-year commitment; eligible after 2 of last 4 completed quarters). **Employers:** <25 covered workers remit **0.46%** (employee withholding only); >=25 remit **0.88%** total. (Ch. 101 of Acts of 2026 shifts employer share from medical to family leave effective Jan 1, 2027.) | [MA PFML Self-Employed](https://www.mass.gov/info-details/paid-family-and-medical-leave-coverage-for-self-employed-individuals), [MA PFML Employer Rates](https://www.mass.gov/info-details/paid-family-and-medical-leave-employer-contribution-rates-and-calculator) |
| **MA Local DBA & Personal Property Tax** | Operating under a name other than your legal name requires a local **Business Certificate (DBA)** with the city/town clerk (M.G.L. c. 110, § 5; typically 4-year renewal). Businesses holding tangible business property (equipment, furniture, inventory) in a MA town must check annual **Personal Property Tax** filing (**Form of List / State Tax Form 2**, due **March 1** to local assessors; check town small-value exemptions). | [MA State Tax Forms](https://www.mass.gov/lists/state-tax-forms) |

---

## IV. Existing Accounting & Tax AI Skills on GitHub (Verified Live Dec 22, 2026)

| Repository | Stars | License | What It Covers | Useful Patterns to Adopt |
|---|---:|---|---|---|
| [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) (`small-business/skills/tax-season-organizer/SKILL.md`) | 38,549 | Apache-2.0 | US federal small-business tax-season organizer: quarterly estimated tax from YTD ledger net income + year-end 1099-NEC / missing W-9 scanner. | Explicit "prep material for CPA, not tax advice" framing; **closed-books precondition gate** before running tax calculations; stating every assumption explicitly. |
| [bex-co/beancount-io](https://github.com/bex-co/beancount-io) (`skills/`) | 1,776 | MIT | Beancount plain-text accounting platform with a dedicated `skills/` directory for agent workflows. | Modular Beancount query & categorization workflows. |
| [openaccountant/skills](https://github.com/openaccountant/skills) | 165 | MIT | 44 open-source financial/accounting skills (P&L, budgeting, tax prep, bookkeeping) following the Agent Skills `SKILL.md` spec (`npx skills add`). | Clean multi-agent `SKILL.md` portability (Claude Code, Cursor, Codex, etc.) and focused single-workflow decomposition. |
| [calef/us-federal-tax-assistant-skill](https://github.com/calef/us-federal-tax-assistant-skill) | 42 | Unspecified | Claude Code skill for US federal individual income tax return prep (Form 1040, W-2, 1099, Schedule C analysis). | Clear trigger keywords in `description` frontmatter; structured form-by-form document checklist. |
| [zph/beancount-skill](https://github.com/zph/beancount-skill) | 35 | GPL-3.0 | Agent skill for Beancount & Fava: syntax, BQL queries, financial analysis, bundled Python analysis script. | Pairing `SKILL.md` instructions with deterministic verification/analysis scripts rather than LLM arithmetic. |
| [Receiptor-AI/bookkeeping-skills](https://github.com/Receiptor-AI/bookkeeping-skills) | 15 | MIT | Open-source bookkeeping skills (receipt intake, categorization, reconciliation) following the `agentskills.io` spec. | Inbox-to-books intake workflow and standardized receipt metadata extraction. |
| [cynco-labs/ai-accounting-skills](https://github.com/cynco-labs/ai-accounting-skills) | 6 | MIT | Agent-native Claude Code accounting skills: bank statements/receipts -> Beancount + Fava -> balancing trial balance -> year-end pack. | **"Hard gates" pattern** (refuse to proceed until trial balance balances and statements reconcile; never invent numbers). |
| [jupid-tax/jupid-skills](https://github.com/jupid-tax/jupid-skills) | 1 | Unspecified | Operating-manual skills for IRS Schedule C (`forms/schedule-c/`) and `workflows/irs-evidence-research` (IRS-only citation-gated research). | **Citation-gated tax research** (require primary IRS/state URLs before asserting any threshold or rate). |
| [mekanics/mcp-beancount](https://github.com/mekanics/mcp-beancount) & [barcia/beancount-mcp](https://github.com/barcia/beancount-mcp) | 1 / 1 | Unspecified / GPL-3.0 | Read-only MCP servers exposing Beancount balances, transactions, and BQL queries as structured agent tools. | Read-only structured ledger query interface (prevents accidental ledger corruption during analysis). |

**Key Takeaway:** No existing public GitHub skill combines **2026-verified US Federal + Massachusetts-specific** small-business accounting/tax rules (including MA's 830 CMR 64H.1.3 SaaS sales tax, MA's non-acceptance of IRS CF/SF for 1099s, MA's $600 1099-K vs federal $20k, MA's 2026 $1,107,750 Fair Share surtax, MA's QBI non-conformity, and the 2026 federal $2,000 1099-NEC / mid-year 76¢ mileage changes). The accompanying generic skill ([ma-us-accounting-taxes](../skills/ma-us-accounting-taxes/SKILL.md)) fills that exact gap while adopting the best patterns above (closed-books hard gates, CPA-prep framing, deterministic verification, citation-gated annual threshold checks).

---

## V. Open-Source Accounting Packages Comparison (Verified Dec 22, 2026)

| Package | Category | Stars | License | Double-Entry Rigor | CLI / Git / AI-Friendliness | Bank Import | Multi-Entity | Schedule C / Tax Reporting | 2026 Maintenance Status |
|---|---|---:|---|---|---|---|---|---|---|
| **[Beancount](https://github.com/beancount/beancount) + [Fava](https://github.com/beancount/fava)** | Plain-Text Accounting (PTA) | 6,329 / 2,649 | GPL-2.0 / MIT | Strict (balance assertions, `bean-check`, multi-currency) | **Best-in-class** (plain text, Git-native, Python API, BQL, Fava web UI) | Plaid/CSV/OFX via Python importers (`beangulp`) | Excellent (separate files or account trees) | Custom BQL queries mapped 1:1 to Schedule C lines | **Active** (Beancount v3 + active Fava) |
| **[hledger](https://github.com/simonmichael/hledger)** | Plain-Text Accounting (PTA) | 4,873 | GPL-3.0 | Strict (balance assertions, `hledger check`) | **Excellent** (fast Haskell CLI, plain text, Git-native, `hledger-web`) | Built-in CSV rules engine (very clean), OFX | Excellent (separate journals or account trees) | Custom account trees + CLI reports | **Very Active** (frequent quarterly releases) |
| **[Ledger](https://github.com/ledger/ledger)** | Plain-Text Accounting (PTA) | 6,092 | BSD-3-Clause | Strict (original PTA; slightly looser date/open checks than Beancount) | Very good (fast C++ CLI, plain text, Git-native) | External scripts / CSV converters | Good (separate journals) | Custom queries | **Maintained** (mature, slower pace than hledger/Beancount) |
| **[Bigcapital](https://github.com/bigcapitalhq/bigcapital)** | Self-hosted Web SMB | 4,348 | AGPL-3.0 | Full double-entry (QuickBooks/Xero alternative) | Good (REST API, TypeScript/Node) | CSV + Plaid/bank feeds (plugin/commercial) | Yes (multi-org) | Standard P&L, Balance Sheet, Trial Balance, AR/AP | **Active** |
| **[ERPNext](https://github.com/frappe/erpnext)** | Self-hosted Web ERP/SMB | 42,376 | GPL-3.0 | Enterprise double-entry | Good (REST API, Python/Frappe, heavy stack) | CSV/OFX + Plaid integration | Excellent (multi-company) | Full accounting, invoicing, payroll, tax templates | **Very Active** (overkill for solo DBAs) |
| **[Odoo Community](https://github.com/odoo/odoo)** | Self-hosted Web ERP/SMB | 56,641 | LGPL-3.0 | Full double-entry (note: full Accounting app is Enterprise; Community needs OCA modules) | Moderate (Python/XML-RPC; heavy) | Bank sync mostly Enterprise / OCA | Yes | Strong with OCA localization | **Very Active** (watch Enterprise paywall) |
| **[Akaunting](https://github.com/akaunting/akaunting)** | Self-hosted Web SMB | 10,405 | **BSL** (source-available, NOT OSI OSS) | Double-entry via paid app/module; base is cash-flow/invoicing | Moderate (PHP/Laravel, REST API) | Paid app store modules | Yes | Basic P&L; many features paywalled | **Active** (commercialized; BSL license) |
| **[Invoice Ninja](https://github.com/invoiceninja/invoiceninja)** | Self-hosted Invoicing | 10,775 | **Elastic License 2.0** (source-available) | **Not** full double-entry (invoicing, expenses, payments) | Good (REST API, webhooks) | Stripe/PayPal/bank feeds | Yes | Invoicing/AR only (pair with a ledger) | **Very Active** (best for invoicing, not GL) |
| **[Crater](https://github.com/crater-invoice/crater)** | Self-hosted Invoicing | 8,365 | AGPL-3.0 | **Not** full double-entry (invoicing/expenses) | Moderate (PHP/Laravel API) | Manual / basic | Single/basic | Invoicing only | **Slow / low activity** compared to Invoice Ninja |
| **[Frappe Books](https://github.com/frappe/books)** | Desktop SMB | 5,020 | AGPL-3.0 | Full double-entry desktop app | Limited (SQLite Electron app) | Basic CSV | Multiple local files | Standard P&L / Balance Sheet | **ARCHIVED** on GitHub (do not adopt) |
| **[GnuCash](https://github.com/Gnucash/gnucash)** | Desktop Personal/SMB | 4,463 | GPL-2.0+ | Strict double-entry (mature since 1998) | Poor for AI (XML/SQLite GUI-centric; Python bindings exist) | OFX/QFX/CSV/AqBanking | Separate book files | Built-in TXF / Schedule C tax export | **Active** (mature desktop standard) |
| **[Firefly III](https://github.com/firefly-iii/firefly-iii)** | Self-hosted Personal | 25,550 | AGPL-3.0 | Double-entry (personal finance oriented) | Good (strong REST API, PHP) | Data Importer (CSV, GoCardless, Spectre) | Single-user oriented | Not built for Schedule C / SMB tax | **Very Active** (great personal, not SMB) |
| **[Actual Budget](https://github.com/actualbudget/actual)** | Self-hosted Personal | 30,993 | MIT | Envelope budgeting (not strict SMB double-entry) | Good (Node/TS API, local-first) | SimpleFIN / GoCardless / CSV | Multiple budget files | Not built for Schedule C / SMB tax | **Very Active** (great personal budgeting) |

### Recommendation Summary
- **For AI-driven, Git-versioned, multi-DBA small-business books:** **Beancount + Fava** (or **hledger**) is decisively the best choice: strict double-entry validation (`bean-check`), zero SaaS lock-in, native Git diffs/audit trail, trivial programmatic ingestion (Plaid/CSV/OFX), clean multi-entity separation, and direct Schedule C BQL reporting.
- **If a traditional web UI with AR/AP invoicing is later needed:** Pair Beancount with **Invoice Ninja** (for client invoicing) or evaluate **Bigcapital** (true AGPL-3.0 SMB web accounting) / **ERPNext** (if growing into full inventory/payroll ERP). Avoid **Frappe Books** (archived) and note **Akaunting's** BSL license / paid-module model.
