---
name: ma-us-accounting-taxes
description: Use when setting up small-business bookkeeping, categorizing transactions, closing monthly books, estimating quarterly taxes, preparing 1099s, filing the yearly local personal property Form of List, or checking US Federal and Massachusetts tax rules for sole proprietors, DBAs, or LLCs.
---

# Massachusetts & US Federal Small-Business Accounting & Taxes

> **Scope & Framing:** This skill produces structured bookkeeping, reconciliation, and CPA-ready tax-prep materials — **not legal or tax advice**. State every assumption explicitly, never invent numbers, and flag ambiguous items for the business owner or a licensed CPA.

---

## 1. Hard Gates (Always Enforce First)

1. **Read-only on financial institutions:** Never initiate payments, transfers, tax filings, or bank changes without explicit owner approval.
2. **Closed-books gate before tax math:** Before computing quarterly estimated taxes or year-end totals, verify that:
   - All bank, credit card, payment processor, and loan accounts are reconciled through the period end.
   - Uncategorized / suspense accounts are reviewed and cleared (or explicitly listed as open items).
   - Double-entry validation passes with zero errors (e.g., `bean-check`, `hledger check`, or balanced Trial Balance).
3. **Verify annual thresholds:** Tax thresholds, mileage rates, and contribution caps change annually (and occasionally mid-year). Baseline figures below are verified for **2026/2027**; for any later tax year, verify against official `irs.gov` and `mass.gov` sources before finalizing numbers.

---

## 2. Bookkeeping & Chart of Accounts Hygiene

1. **Separate entities strictly:** Maintain one account tree / ledger per distinct business (DBA or LLC) and keep dedicated business bank/card accounts.
2. **No commingling on the P&L:**
   - Personal spending from a business account -> `Equity:Owner-Draws` (NOT a business expense).
   - Personal funds deposited into a business account -> `Equity:Owner-Contributions` (NOT business revenue).
   - Credit card payments & inter-account transfers -> Asset/Liability transfers (must net to zero).
3. **Map expense accounts 1-to-1 to IRS Schedule C lines:**
   - Line 8 Advertising | Line 9 Car & Truck | Line 11 Contract Labor | Line 15 Insurance | Line 17 Legal & Professional | Line 18 Office Expense | Line 20 Rent/Lease | Line 22 Supplies | Line 23 Taxes & Licenses | Line 24a Travel | Line 24b Deductible Meals (50%) | Line 25 Utilities | Line 27a Other Expenses (Software/SaaS, Bank/Merchant Fees, Hosting, Dues).
4. **Personal-to-business converted equipment:** property previously owned personally and later contributed or converted to business use is generally **ineligible for Section 179 expensing and bonus depreciation**. Its depreciable tax basis is the **lesser of fair market value (FMV) at conversion or the adjusted original cost basis**. An Operating Agreement contribution schedule or Exhibit A should therefore record both the FMV at contribution/conversion and the original cost and adjusted tax basis for each asset. Confirm depreciation treatment with a CPA.
5. **Receipt & record retention (IRS Pub 583):**
   - Retain itemized receipts (vendor, date, amount, items, business purpose) — bank statements alone are insufficient.
   - Keep general tax records **3 years** (best practice: **6–7 years**); employment tax records **4 years**; bad debt / worthless securities **7 years**; asset/equipment basis records **life of asset + 3 years**; filed returns & W-9s **indefinitely**.

---

## 3. Monthly Close & Reconciliation Workflow

Run at the end of each month (or before any tax review):
1. **Ingest & dedupe:** Import settled transactions only (skip pending); deduplicate by unique transaction ID.
2. **Categorize:** Apply deterministic rules first; route ambiguous, mixed-use, or new-vendor items to an explicit review queue instead of guessing.
3. **Reconcile:** Match ledger ending balances against every bank, card, payment processor, and loan statement.
4. **Validate:** Run double-entry check (`bean-check` / Trial Balance) and verify inter-account transfers clear to `$0.00`.
5. **Report:** Produce per-business **P&L (MTD + YTD)**, **Balance Sheet**, **Uncategorized/Review list**, and an updated **Tax Reserve estimate** (typically 25–35% of net profit, adjusted for marginal bracket + SE tax).

---

## 4. US Federal Tax Checklist (2026/2027 Verified Baseline)

- **Core Forms:** Sole proprietor / single-member LLC -> **Schedule C (Form 1040)** (one per DBA) + **Schedule SE**. Multi-member LLC -> **Form 1065** + K-1s (due Mar 15) unless electing S-Corp (Form 1120-S) or C-Corp (Form 1120).
- **Self-Employment Tax (Schedule SE):** **15.3%** (12.4% Social Security + 2.9% Medicare) on **92.35%** of net Schedule C earnings (if >= $400). **2026 SS wage base: $184,500.** Additional **0.9%** Medicare surtax above $200k single / $250k MFJ. Deduct **50% of SE tax** above-the-line (Form 1040 Schedule 1).
- **QBI Deduction (IRC § 199A):** Permanent for 2026+. Up to **20%** of Qualified Business Income (Form 8995 / 8995-A), subject to income/SSTB/wage limits, plus the post-2025 **Minimum Deduction for Active Qualified Business Income (MDA-QBI)**.
- **Quarterly Estimated Taxes (Form 1040-ES):** Required if expecting to owe **$1,000+**.
  - **Safe harbor:** >= **90%** of current-year tax OR **100%** of prior-year tax (**110%** if prior-year AGI > **$150,000**; $75,000 MFS).
  - **2026/2027 Due Dates:** Apr 15, 2026 | Jun 15, 2026 | Sep 15, 2026 | Jan 15, 2027.
- **1099-NEC & W-9 Compliance:**
  - Always collect **Form W-9** before paying US non-corporate contractors (avoids 24% backup withholding).
  - **2026 Threshold:** **$2,000** for payments made in 2026 (up from $600 for 2025 payments; inflation-adjusted after 2026). Due **Jan 31**. E-file mandatory (IRIS/FIRE) if filing **>= 10** aggregate information returns.
  - **Form 1099-MISC:** the same **$2,000** threshold applies to most 1099-MISC payments starting in 2026. **Royalty trap:** royalties of **$10** or more are still reportable on **Form 1099-MISC Box 2**, so do not describe discretionary grants or contractor payments as royalties.
- **Contributor grants and international payouts:** before issuing contributor grants or contractor payments, collect **Form W-9** from US persons or **Form W-8BEN** (individuals) / **Form W-8BEN-E** (entities) from non-US persons, withhold where required (24% backup withholding for a missing or invalid US TIN; up to 30% on US-source payments to foreign persons unless reduced by treaty), and run **OFAC** sanctions screening on payees.
- **Massachusetts independent contractor test (M.G.L. c. 149, § 148B):** for Massachusetts wage and hour purposes, an individual performing services is presumed to be an employee unless the hiring entity proves all three ABC prongs: (A) freedom from control and direction, (B) the service is performed **outside the usual course of the business** of the employer, and (C) the individual is customarily engaged in an independently established trade or business of the same nature. Prong B is especially strict, so treating people who do the business's core work as contractors is high-risk. Review contractor arrangements, and any grants tied to contributed work, with Massachusetts employment counsel.
- **Form 1099-K:** Federal TPSO threshold is **> $20,000 AND > 200 transactions** (all business income remains taxable regardless of receiving a 1099-K).
- **2026 Standard Mileage Rate (Mid-Year Split!):**
  - **Jan 1 – Jun 30, 2026:** **72.5¢/mile** (business).
  - **Jul 1 – Dec 31, 2026:** **76.0¢/mile** (business).
  - Require a contemporaneous mileage log (date, destination, purpose, miles).
- **Home Office Deduction:** Must be regular and exclusive business use. Choose **Simplified** (**$5/sq ft**, max 300 sq ft = **$1,500/yr**, no depreciation recapture) OR **Actual** (**Form 8829**).
- **Daycare / Home-Based Child Care Time-Space % (IRC § 280A(c)(4); IRS Pub. 587):** Regular daycare use qualifies even without exclusive use, if the provider is licensed, has applied for, or is exempt from state licensing. A sole proprietor filing Schedule C deducts on **Form 8829**: business area % x time % (daycare hours / total hours in the year, e.g. 8,760) = indirect-expense %; direct expenses of the daycare space use the time % only. Keep an hours log (care hours plus prep/cleanup time).
  - **S-Corp owners:** an owner-employee cannot use Form 8829. Recover home-use costs through a written **Accountable Plan** reimbursement instead. Renting the home to the S-Corp gives the owner no deduction for that rental (IRC § 280A(c)(6)), and unreimbursed employee expenses are not deductible (IRC § 67(h)).
- **2026 Self-Employed Retirement Caps:**
  - **SEP-IRA:** Up to 25% of compensation (~20% of net SE earnings), max **$72,000** (max comp $360,000).
  - **Solo 401(k):** **$24,500** employee deferral; **$72,000** combined limit under 50 (+$8,000 catch-up age 50+; +$11,250 age 60–63).

---

## 5. Massachusetts Tax Checklist (2026/2027 Verified Baseline)

- **MA Form 1 + MA Schedule C:** Required for every federal Schedule C filed (one per business). MA accepts the **$5/sq ft (max $1,500)** simplified home office deduction.
- **Rates & 4% Fair Share Surtax:** **5.00%** flat rate on ordinary/business income & LTCG (**8.5%** on STCG). Additional **4% surtax** on MA taxable income over **$1,107,750 in 2026**. Married couples filing MFJ federally must file jointly in MA.
- **Key MA vs. Federal Divergences:**
  - MA does **NOT** allow the federal **§ 199A QBI deduction**.
  - MA does **NOT** allow federal **bonus depreciation** (§ 168(k)).
  - MA does **NOT** allow Traditional IRA deductions.
- **MA Quarterly Estimated Taxes (Form 1-ES via MassTaxConnect):**
  - Required if expected MA tax due not subject to withholding exceeds **$400**.
  - **Safe harbor:** >= **80%** of current-year MA tax (or 100% of prior-year MA tax).
  - **2026/2027 Due Dates:** Apr 15, 2026 | **Jun 16, 2026** | Sep 15, 2026 | Jan 15, 2027.
- **MA Sales & Use Tax (6.25%) — Software/SaaS Trap (830 CMR 64H.1.3):**
  - **Prewritten software AND SaaS (remotely accessed prewritten software)** are **taxable at 6.25%** in MA.
  - Pure **custom software** and professional consulting/services are generally **exempt** — always state services separately on invoices.
  - Purchases of taxable software/equipment from out-of-state vendors without MA tax require **6.25% MA use tax**.
  - **Proposed 830 CMR 64H.1.10 (Computer Software and Related Transactions):** MA DOR published a proposed regulation on **Dec 4, 2026** (with a proposal to repeal 830 CMR 64H.1.3); public hearing **Jan 13, 2027**; the proposed text applies to tax periods on and after **Apr 1, 2027**. It clarifies sales tax on software, SaaS, and digital products, and its proposed examples treat platform-as-a-service and infrastructure-as-a-service as taxable standardized software. It is **proposed only** and may change; track adoption.
  - **Physical vs. economic nexus:** a business with a Massachusetts physical presence is an in-state seller and must register and collect tax from the first dollar of taxable sales; the **$100,000** economic-nexus threshold applies only to out-of-state remote sellers without a Massachusetts physical presence.
  - Meals tax (if applicable): **6.25%** state + optional **0.75%** local (**7.00%** total).
- **MA 1099-NEC & 1099-K Trap:**
  - **MA does NOT accept IRS CF/SF as a substitute** — file 1099s **directly with MA DOR via MassTaxConnect** (e-file required if >= 50 forms).
  - **1099-NEC and 1099-K due Jan 31.**
  - **MA 1099-K threshold remains $600** (much lower than the federal $20k/200-txn threshold).
- **MA PFML:** Self-employed individuals are exempt by default, or may voluntarily opt in at **0.88%** (2026 & 2027; capped at $184,500 SS wage base; 3-year commitment). Employers with W-2 staff remit **0.46%** (<25 covered workers, employee share only) or **0.88%** (>=25).
- **MA S-Corp Owner-Employee Payroll Taxes:** Besides the **$456** MA Form 355S minimum corporate excise, an S-Corp paying W-2 wages to an owner-employee triggers **MA DUA** unemployment contributions (**2.42%** 2026 new-employer rate on the first **$15,000** of wages = **$363**), **FUTA** (**$42** per employee), and **MA PFML** (**0.46%** for employers with fewer than 25 covered individuals), plus payroll administration and Form 1120-S/355S prep. W-2 wages paid to the owner are not qualified business income for the federal **20%** QBI deduction (IRC § 199A(c)(4)). Model these before recommending an S-Corp election.
- **Local MA Filings:** Register/renew **Business Certificate (DBA)** with the city/town clerk (M.G.L. c. 110, § 5; typically 4 years). See the yearly **Form of List** below for local personal property tax.
- **Yearly local Personal Property Form of List (State Tax Form 2, M.G.L. c. 59, § 29): every business, every MA town, every year:**
  - **What:** a return of all taxable business personal property (machinery, tools and equipment, furniture and fixtures, merchandise, unregistered vehicles, etc.) **owned or held on January 1**, filed with the town's **Board of Assessors** for the *next* fiscal year. For example, property held Jan 1, 2027 goes on the **FY2028** Form of List.
  - **Who:** individuals, sole-proprietor DBAs, partnerships, trusts, LLCs and corporations with business property in the town. Household furnishings and effects at an individual's home are exempt (G.L. c. 59, § 5, cl. 20). Business property kept at a home-based business is not exempt.
  - **When:** due **March 1**, unless the assessors grant a written extension. Towns typically mail one notice in January and warn that it is the only notice.
  - **Penalty for not filing:** the assessors may estimate the value (G.L. c. 59, § 36) and bill tax on that estimate. Filing late, or not at all, also limits the right to an abatement. Lists are confidential (G.L. c. 59, § 32).
  - **Prep all year:**
    - Keep a fixed-asset register for each business: description, year of manufacture, year of purchase, purchase price, current estimated market value, and whether it's owned or leased.
    - Take a dated Jan 1 inventory of each business's equipment every year.
    - Record each business's town assessor account number.
    - Tell the assessor about any name or entity change (a DBA renamed, or moved into an LLC) on the form or in a cover note.
  - **Calendar:** set a reminder around **Feb 1** each year for every business in each town, file by March 1, and keep a copy of the filed list with that year's tax records.

---

## 6. Quarterly & Year-End Deliverables

### Quarterly Estimated Tax Packet
1. Confirm closed books through quarter-end.
2. Annualize YTD net profit per business (or use prior-year safe harbor).
3. Compute Federal Form 1040-ES (income tax + SE tax - 1/2 SE deduction - QBI) and MA Form 1-ES (5% + surtax check, NO QBI).
4. Present side-by-side **Safe Harbor vs. Annualized** payment options with exact IRS Direct Pay / MassTaxConnect due dates.

### Year-End CPA & 1099 Packet
1. **1099-NEC scan (early January):** List all non-corporate contractors paid via cash/check/ACH/Zelle (exclude credit card/PayPal/Stripe payments reported on 1099-K), flag any >= **$2,000** (for 2026 payments), and flag missing **W-9s** immediately. Remind owner of both **IRS IRIS** and **MA MassTaxConnect** direct filing by **Jan 31**.
2. **Closed-books bundle:** Per-business Schedule C line summary, full-year P&L, Balance Sheet, Trial Balance, 1099-NEC/1099-K reconciliation against gross receipts, home office & mileage logs (split Jan–Jun vs. Jul–Dec for 2026!), and a list of open questions for the CPA.
3. **Audit-readiness check:** Flag repeated Schedule C losses, round-number estimates, missing receipts on large purchases, or 1099 gross-receipts mismatches before handing off to the CPA.
