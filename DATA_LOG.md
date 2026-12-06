# Data log — Use Case 2 (IT Companies in India)

Owner: **P1 (data ingestion & preprocessing)**
This file records what data we use, where it came from, every decision we made about it and why, and what failed. Teammates: read this before using any number from the reports.

---

## 1. Sources (what we use)

| Company | NSE | Report | File in `data/raw/` | Pages | Size | Status |
|---|---|---|---|---|---|---|
| Wipro | WIPRO | Integrated Annual Report 2025-26 | `wipro_fy26.pdf` | 548 | 16.8 MB | downloaded |
| TCS | TCS | Integrated Annual Report 2025-26 | `tcs_fy26.pdf` | 360 | 30.4 MB | downloaded |
| Infosys | INFY | Integrated Annual Report 2025-26 | `infosys_fy26.pdf` | 383 | 8.9 MB | downloaded |
| HCLTech | HCLTECH | Integrated Annual Report 2025-26 | `hcltech_fy26.pdf` | 462 | 16.0 MB | downloaded |
| Tech Mahindra | TECHM | Integrated Annual Report 2025-26 | `techm_fy26.pdf` | 683 | 14.7 MB | downloaded |

- Full register with URLs and download dates: [`data/source_register.csv`](data/source_register.csv)
- File checks (size, SHA-256, pages, text present): `data/processed/download_check.csv`, produced by `preprocessing/check_downloads.py`
- PDFs are **not in git** (large, third-party). Each teammate downloads them from the URLs in the register.

---

## 2. Decisions and why

| # | Decision | Why |
|---|---|---|
| D1 | **Use 5 companies** (brief requires ≥ 3) | Gives a backup if one report extracts badly; five large NSE IT firms make a fair peer group. |
| D2 | **Use only official annual reports** from company investor-relations pages | Brief: answers must come *solely* from annual reports; IR pages are "High (primary)" credibility. News, broker notes and sites like Screener/Moneycontrol are out of scope. |
| D3 | **Use the full integrated annual report**, not section PDFs | Brief says prefer the full report over summaries; a single file gives one consistent page numbering for citations. |
| D4 | **Same fiscal year for all: FY2025-26 (1 Apr 2025 – 31 Mar 2026)** | Brief Assumption 2: reports must cover the same fiscal year so numbers are comparable. All four checked reports mention "March 31, 2026" hundreds of times. |
| D5 | **Same accounting standard: Ind AS** | Brief Assumption 2. All reports contain Ind AS statements. Some also have IFRS/USD figures — we do **not** use those for comparison. |
| D6 | **Use consolidated figures, not standalone** | Consolidated = whole group. Standalone = only the parent company and is much smaller for some firms, so mixing them would be wrong. |
| D7 | **Currency: Indian rupees (₹) only** | Every report states Ind AS figures in ₹. Mixing ₹ and US$ would need an exchange rate (a judgement call). |
| D8 | **Keep the unit as printed, and add a converted ₹ crore value** | TCS, Infosys and HCLTech report in **₹ crore**; Wipro and Tech Mahindra report in **₹ million** (both confirmed from their "₹ in million" table headers). 1 crore = 10 million, so `crore = million ÷ 10` — exact, no assumption. We keep the printed value so anyone can check it against the PDF page. |
| D9 | **Did not look for "same-unit" versions of the reports** | None exist — each company publishes only one official version. A crore version of Wipro would have to come from a third-party site, which D2 forbids. |
| D10 | **Use reported figures, not constant-currency growth** | Constant-currency growth is a management metric each company calculates differently. |
| D11 | **Note definition differences next to the number** | Attrition, headcount and geography segments are defined differently by each company (e.g. TCS: North America / UK / Continental Europe; Wipro: Americas 1 / Americas 2 / Europe / APMEA). We state the difference instead of pretending they are identical. |
| D12 | **Identify every PDF by its content, not its filename** | e.g. HCLTech's file was just `Annual-Report-2025-26.pdf`; confirmed from page text (HCL Group 50th anniversary message). |
| D13 | **Record SHA-256 of each file** | Proves exactly which version of the report we used if a judge asks. |

### Fields every extracted number will carry
```
company, metric, value_as_printed, unit_as_printed, value_crore,
fiscal_year, basis (consolidated/standalone), pdf_page, printed_page
```

---

## 3. Known data problems (to handle in extraction)

| Problem | Where seen | Why it matters | Plan |
|---|---|---|---|
| **PDF page ≠ printed page.** Many pages are two-page spreads. | Wipro: PDF p41 = printed p67. Infosys: PDF p3 = printed p5. TCS: PDF p4 shows printed 04 and 05. | Citations must use the page a reader sees, or citation accuracy fails. | Read the printed page number from each page's text; store both `pdf_page` and `printed_page`. |
| **Ligatures dropped** — some letter pairs vanish from extracted text. | HCLTech: "Report" → "Repor", "performance" → "perormance". | Search for "report" / "performance" would miss those pages. | Detect and repair during cleaning; check with a word-list test. |
| **₹ symbol extracts as a wrong character** | Wipro: "(I in millions …)". Tech Mahindra: "(` in Million)". | Unit detection could miss rupee values. | Map each report's glyph back to ₹ in cleaning (different per report). |
| **Repeated headers/footers** | Wipro: "WIPRO INTEGRATED ANNUAL REPORT 2025-26" on 277 pages. | Noise in every chunk; hurts retrieval. | Strip lines that repeat on many pages. |
| **No bookmarks / table of contents in the PDF** | Wipro | Can't get section names for free. | Detect section headings from page text. |
| **Multi-column layouts and tables** | All reports | Plain extraction can mix columns. | Use layout-aware extraction; extract tables separately. |

---

## 4. Failed attempts

| # | What we tried | What happened | What we did instead |
|---|---|---|---|
| F1 | Download all reports by script (`curl`) | TCS, Infosys, HCLTech and Tech Mahindra sites returned **HTTP 403** (bot protection). NSE archive returned 503. Only Wipro worked. | Downloaded those in a normal browser and recorded the method in the register. |
| F2 | Find a direct PDF link for HCLTech | Its download link is a web page ("Preparing your download…"), not a PDF. | Downloaded via browser. |
| F3 | Guess the Tech Mahindra report URL from its BRSR file name (`tml-ar-fy2026.pdf`, `tml-integrated-annual-report-fy2026.pdf`, …) | All returned 403. On this site 403 means "file does not exist" (the real BRSR link returned 206). Web search also didn't find it. | Read the links on the Tech Mahindra investors page: the real name uses `fy-2025-2026`. Downloaded by script. |

---

## 5. How to reproduce

1. Download each PDF from the URL in `data/source_register.csv` and save it in `data/raw/` using the exact filename in the `file` column.
2. From the repo root run:
   ```
   python preprocessing/check_downloads.py
   ```
   Every row should say `yes`. `MISSING` means a wrong filename; `NO - looks scanned` means the PDF has no text (choose another report — brief Assumption 1).

Requirements: Python 3.10+, `PyMuPDF`.

---

## 6. Next steps (P1)
- [x] Download Tech Mahindra FY26 report; confirm its unit (₹ million) and update D8.
- [ ] Extraction: page-by-page text with `pdf_page` + `printed_page`, cleaning (ligatures, ₹, headers), tables.
- [ ] Chunking for P2's retrieval (`chunks.jsonl`).
- [ ] Spot-check 30 random pages and record the accuracy here.
