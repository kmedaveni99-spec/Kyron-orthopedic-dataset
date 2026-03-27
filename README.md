# Kyron Dataset — Orthopedic Surgery Practices (US)

Multi-part research project: build a structured dataset of orthopedic surgery practices in the United States, evaluate their inbound scheduling systems, and identify AI failure modes.

---

## Project Structure

```
Kyron_dataset/
├── README.md                         ← You are here
├── data/
│   ├── raw/                          ← Source NPPES data (not modified)
│   │   ├── monthly/                  Full monthly NPI dump (March 2026)
│   │   ├── weekly/                   Weekly delta files (3 weeks)
│   │   └── deactivated/             Deactivated NPI reports
│   └── output/                       ← Final deliverables
│       ├── orthopedic_practices_deliverable1.csv
│       ├── orthopedic_practices_deliverable1.xlsx
│       ├── orthopedic_practices_deliverable1_deduped.csv
│       ├── orthopedic_practices_deliverable1_deduped.xlsx
│       ├── orthopedic_practices_deliverable1_top5000.csv
│       ├── orthopedic_practices_deliverable1_top5000.xlsx
│       ├── orthopedic_practices_deliverable1_simple.csv
│       ├── orthopedic_practices_deliverable1_simple.xlsx
│       ├── orthopedic_practices_deliverable1_simple_top5000.csv
│       ├── orthopedic_practices_deliverable1_simple_top5000.xlsx
│       ├── orthopedic_practices_final500_submission.csv
│       ├── orthopedic_practices_final500_submission.xlsx
│       ├── orthopedic_practices_final500_submission_simple.csv
│       ├── orthopedic_practices_final500_submission_simple.xlsx
│       ├── DELIVERABLE1_NEXT_STEPS.md
│       ├── DELIVERABLE1_TOP5000_NEXT_STEPS.md
│       └── FINAL500_SUBMISSION_NOTE.md
├── scripts/
│   ├── 01_generate_dataset.py        Extract ortho practices from NPPES
│   ├── 02_cleanup.py                 Data quality cleanup
│   ├── 03_apply_enums.py             Enum constraints + Excel dropdowns
│   ├── 04_apply_ranking.py           Call priority scoring & ranking
│   ├── 05_validate.py                Final quality validation
│   └── analysis/                     Exploratory / one-off scripts
│       ├── audit_deliverable1.py
│       ├── deep_audit.py
│       ├── finalize_deliverables.py
│       ├── patch_cities.py
│       └── rank_analysis.py
└── logs/
    ├── run_log.txt
    └── run_log2.txt
```

---

## Deliverables

| # | Deliverable | Status | File |
|---|-------------|--------|------|
| 1 | Orthopedic practices dataset (≥1,000 rows) | ✅ Complete (18,108 practices) | `data/output/orthopedic_practices_deliverable1.csv` |
| 1A | Simplified handoff version for next-step calling | ✅ Complete | `data/output/orthopedic_practices_deliverable1_simple.xlsx` |
| 1B | Deduped practice-location export | ✅ Complete | `data/output/orthopedic_practices_deliverable1_deduped.xlsx` |
| 1C | Top-5000 deduped calling file | ✅ Complete | `data/output/orthopedic_practices_deliverable1_simple_top5000.xlsx` |
| 1D | Final 500 submission package (all 50 states) | ✅ Complete | `data/output/orthopedic_practices_final500_submission.xlsx` |
| 2 | Scheduling call classifications (Cat A–D) | 🔲 Columns ready — fill during calls | Same file, columns 34–42 |
| 3 | AI failure modes for AI-enabled practices | 🔲 Columns ready — fill after calling | Same file, columns 43–49 |
| 4 | YouTube walkthrough video (~10 min) | 🔲 Record after completing Steps 1–3 | External link |

---

## Dataset Summary

- **18,108** orthopedic surgery practices (organizations, not solo physicians)
- **56 columns** in the main deliverable including ranking, handoff helper columns, contact info, taxonomy, and Step 2/3 fields
- **28 columns** in a simplified handoff file for non-technical reviewers/callers
- **54 states/territories** covered (all 50 + DC, GU, PR, VI)
- **100% phone coverage** — every row has a validated 10-digit phone number
- **Source:** CMS NPPES public-domain data (no scraping, no TOS violations)

### Call Priority Ranking

Every practice is scored 0–100 and assigned a tier:

| Tier | Count | Description |
|------|-------|-------------|
| Tier 1 | 4,787 | Call first — high-confidence ortho, unique phone, recent data |
| Tier 2 | 11,322 | Solid practices, minor data concerns |
| Tier 3 | 1,979 | Call if time — may be multi-specialty or stale |
| Tier 4 | 20 | Low priority — shared phones, subparts |

Within each tier, practices are **round-robin sorted by state** so the first 50 calls cover 50 states.

### Main deliverable format

The main deliverable now puts the most useful fields first:

1. practice name
2. NPI
3. main phone
4. phone source
5. direct/shared phone helper flags
6. priority rank / tier / score
7. call queue
8. priority reason
9. recommended next step

This makes the main dataset easier to open and use without hunting through metadata columns.

### Simplified handoff file

Use `orthopedic_practices_deliverable1_simple.xlsx` if someone only needs:

- who to call first
- what phone number to use
- why the row is prioritized
- which Step 2 columns to fill in next

### Deduped top-5000 working set

If you want a tighter calling batch with duplicate practice locations removed, use:

- `orthopedic_practices_deliverable1_top5000.xlsx`
- `orthopedic_practices_deliverable1_simple_top5000.xlsx`
- `DELIVERABLE1_TOP5000_NEXT_STEPS.md`

This set:

- removes duplicate practice-location rows using normalized
  `Organization Name + Practice Address Line 1 + Practice City + Practice State`
- keeps the highest-ranked record in each duplicate group
- limits the working set to the top **5,000** ranked practices

### Final 500 submission set

For final submission, use:

- `orthopedic_practices_final500_submission.xlsx`
- `orthopedic_practices_final500_submission.csv`

Also available:

- `orthopedic_practices_final500_submission_simple.xlsx`
- `orthopedic_practices_final500_submission_simple.csv`
- `FINAL500_SUBMISSION_NOTE.md`

This package:

- has exactly **500 rows**
- covers **all 50 US states**
- keeps required fields in every row (name, phone, city/state)
- remains deduped at practice-location level
- keeps ranking + Step 2/3 columns for next-step work

### Enum Columns (dropdown-validated in Excel)

| Column | Allowed Values |
|--------|----------------|
| Call Status | Not Called · Called · Unreachable · Wrong Number · Disconnected |
| Cat A–D | Human · AI · Voicemail · No Answer · N/A |
| Scheduling System Type | Human Only · AI Only · Hybrid · Voicemail Only · IVR Only · N/A |
| Phone Tree Depth | 0 · 1 · 2 · 3 · 4 · 5+ |
| AI System Detected | Yes · No |
| AI Failure Category | Routing Failure · Comprehension Failure · Hang/Disconnect · Infinite Loop · Wrong Info · No Escalation Path · Language Barrier · Other |

---

## How to Run

All scripts use project-relative paths via `Path(__file__)` — run from anywhere.

```bash
# Step 1: Generate dataset from raw NPPES data (~2 min)
python3 scripts/01_generate_dataset.py

# Step 2: Clean up data quality issues
python3 scripts/02_cleanup.py

# Step 3: Apply enum constraints + Excel dropdowns
python3 scripts/03_apply_enums.py

# Step 4: Apply call priority ranking
python3 scripts/04_apply_ranking.py

# Step 5: Validate everything passes
python3 scripts/05_validate.py

# Step 6: Build the simplified handoff file + quick guide
python3 scripts/06_make_deliverable1_simple.py

# Step 7: Create deduped exports and a top-5000 calling batch
python3 scripts/07_prepare_top5000.py

# Step 8: Build final 500-row submission package (all 50 states)
python3 scripts/08_prepare_final500_submission.py
```

### Requirements

- Python 3.10+
- pandas
- openpyxl (for Excel export with dropdowns)

---

## Data Source

**NPPES (National Plan and Provider Enumeration System)**
- Publisher: CMS (Centers for Medicare & Medicaid Services)
- License: Public domain
- Download: https://download.cms.gov/nppes/NPI_Files.html
- File used: `npidata_pfile_20050523-20260308.csv` (March 2026 full monthly)

### Filters Applied

1. **Entity Type Code = '2'** — Organizations only (not solo physicians)
2. **Taxonomy match** — At least one of 15 taxonomy slots matches an orthopedic surgery code (9 NUCC codes covering all subspecialties)
3. **Not deactivated** — NPI Deactivation Date is blank
4. **US-based** — Country code is blank or 'US'

# Kyron-orthopedic-dataset
