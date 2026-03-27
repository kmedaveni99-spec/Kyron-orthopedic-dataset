#!/usr/bin/env python3
"""
===============================================================================
Apply ENUM constraints to status/category columns and add Excel dropdowns.
===============================================================================
Columns that get enum treatment:

  EXISTING (pre-populated):
    - Address Flag:           "", "PO Box"
    - Phone Shared Flag:      "", "Shared"
    - Is Organization Subpart: "Y", "N"

  STEP 2 — CALLING (to be filled manually):
    - Call Status:             "Not Called", "Called", "Unreachable", "Wrong Number", "Disconnected"
    - Cat A–D:                 "Human", "AI", "Voicemail", "No Answer", "N/A"
    - Scheduling System Type:  "Human Only", "AI Only", "Hybrid", "Voicemail Only", "IVR Only", "N/A"
    - Phone Tree Depth:        "0", "1", "2", "3", "4", "5+"

  STEP 3 — AI ANALYSIS (to be filled manually):
    - AI System Detected:      "Yes", "No", ""
    - AI Failure Category:     "Routing Failure", "Comprehension Failure", "Hang/Disconnect",
                                "Infinite Loop", "Wrong Info", "No Escalation Path",
                                "Language Barrier", "Other", ""
===============================================================================
"""

import pandas as pd
from pathlib import Path

try:
    from openpyxl import load_workbook
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    load_workbook = None
    DataValidation = None
    PatternFill = Font = Alignment = Border = Side = None
    get_column_letter = None
    HAS_OPENPYXL = False

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "output"
CSV  = DATA_DIR / "orthopedic_practices_deliverable1.csv"
XLSX = DATA_DIR / "orthopedic_practices_deliverable1.xlsx"

STEP2_STEP3_COLUMNS = {
    "Call Status": "",
    "Call Date": "",
    "Call Time": "",
    "Cat A: Follow-up During Hours": "",
    "Cat B: New Patient During Hours": "",
    "Cat C: Follow-up After Hours": "",
    "Cat D: New Patient After Hours": "",
    "Phone Tree Depth": "",
    "Phone Tree Notes": "",
    "Scheduling System Type": "",
    "Scheduling Notes": "",
    "AI System Detected": "",
    "AI System Name (if known)": "",
    "AI Failure Mode": "",
    "AI Failure Notes": "",
    "AI Failure Category": "",
}

# ── Define all enums ────────────────────────────────────────────────────
ENUM_DEFINITIONS = {
    # Column name → (allowed_values, default_for_empty)
    "Call Status": {
        "values": ["Not Called", "Called", "Unreachable", "Wrong Number", "Disconnected"],
        "default": "Not Called",
    },
    "Cat A: Follow-up During Hours": {
        "values": ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
        "default": "",
    },
    "Cat B: New Patient During Hours": {
        "values": ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
        "default": "",
    },
    "Cat C: Follow-up After Hours": {
        "values": ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
        "default": "",
    },
    "Cat D: New Patient After Hours": {
        "values": ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
        "default": "",
    },
    "Scheduling System Type": {
        "values": ["Human Only", "AI Only", "Hybrid", "Voicemail Only", "IVR Only", "N/A", ""],
        "default": "",
    },
    "Phone Tree Depth": {
        "values": ["0", "1", "2", "3", "4", "5+", ""],
        "default": "",
    },
    "AI System Detected": {
        "values": ["Yes", "No", ""],
        "default": "",
    },
    "AI Failure Category": {
        "values": [
            "Routing Failure",
            "Comprehension Failure",
            "Hang/Disconnect",
            "Infinite Loop",
            "Wrong Info",
            "No Escalation Path",
            "Language Barrier",
            "Other",
            "",
        ],
        "default": "",
    },
    "Address Flag": {
        "values": ["PO Box", ""],
        "default": "",
    },
    "Phone Shared Flag": {
        "values": ["Shared", ""],
        "default": "",
    },
    "Is Organization Subpart": {
        "values": ["Y", "N"],
        "default": "N",
    },
}

def main():
    print("=" * 65)
    print("  APPLYING ENUM CONSTRAINTS")
    print("=" * 65)

    df = pd.read_csv(CSV, dtype=str).fillna("")

    # ── 0. Ensure Step 2 / Step 3 columns exist ─────────────────────────
    print("\n0. Ensuring Step 2 / Step 3 columns exist...\n")
    created = 0
    for col, default in STEP2_STEP3_COLUMNS.items():
        if col not in df.columns:
            df[col] = default
            created += 1
            print(f"   Added missing column: {col}")
    if created == 0:
        print("   All Step 2 / Step 3 columns already present")

    # ── 1. Apply defaults for empty enum columns ────────────────────────
    print("\n1. Setting defaults for empty enum columns...\n")
    for col, spec in ENUM_DEFINITIONS.items():
        if col not in df.columns:
            print(f"   ⚠️  Column '{col}' not found — skipping")
            continue
        default = spec["default"]
        allowed = spec["values"]

        # Set default where empty
        empty_mask = pd.Series(df[col].str.strip().eq(""), index=df.index)
        empty_count = int(empty_mask.sum())
        if default and empty_count > 0:
            df.loc[empty_mask, col] = default
            print(f"   {col}: set {empty_count:,} empty → '{default}'")

        # Report any out-of-range values
        current_vals = df[col].unique()
        invalid = [v for v in current_vals if v not in allowed]
        if invalid:
            print(f"   ⚠️  {col}: {len(invalid)} invalid values found: {invalid[:5]}")

    # ── 2. Save CSV ─────────────────────────────────────────────────────
    df.to_csv(CSV, index=False, encoding="utf-8")
    print(f"\n✅ CSV saved: {CSV.name}")

    # ── 3. Create Excel with dropdown validations ───────────────────────
    print("\n2. Building Excel with dropdown validations...")

    df.to_excel(XLSX, index=False, engine="openpyxl")

    if not HAS_OPENPYXL:
        print("   ⚠️  openpyxl not available — Excel saved without dropdowns")
        return

    wb = load_workbook(XLSX)
    ws = wb.active

    # Build column-name → column-letter map
    col_map = {}
    for idx, cell in enumerate(ws[1], start=1):
        col_map[cell.value] = get_column_letter(idx)

    max_row = ws.max_row

    # Style: header row
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    enum_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    step2_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    step3_fill = PatternFill(start_color="D6DCE4", end_color="D6DCE4", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin")
    )

    step2_cols = {"Call Status", "Call Date", "Call Time",
                  "Cat A: Follow-up During Hours", "Cat B: New Patient During Hours",
                  "Cat C: Follow-up After Hours", "Cat D: New Patient After Hours",
                  "Phone Tree Depth", "Phone Tree Notes",
                  "Scheduling System Type", "Scheduling Notes"}
    step3_cols = {"AI System Detected", "AI System Name (if known)",
                  "AI Failure Mode", "AI Failure Notes", "AI Failure Category"}

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = thin_border

        # Color-code Step 2/3 columns
        col_name = cell.value
        if col_name in step2_cols:
            cell.fill = PatternFill(start_color="C65911", end_color="C65911", fill_type="solid")
        elif col_name in step3_cols:
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    # Add data validations for enum columns
    validations_added = 0
    for col_name, spec in ENUM_DEFINITIONS.items():
        if col_name not in col_map:
            continue
        letter = col_map[col_name]
        allowed = [v for v in spec["values"] if v]  # exclude empty for dropdown display
        if not allowed:
            continue

        formula = '"' + ",".join(allowed) + '"'
        dv = DataValidation(
            type="list",
            formula1=formula,
            allow_blank=True,
            showDropDown=False,  # False = SHOW dropdown (openpyxl quirk)
            showErrorMessage=True,
            errorTitle="Invalid Value",
            error=f"Allowed: {', '.join(allowed)}",
            promptTitle=col_name,
            prompt=f"Choose: {', '.join(allowed)}",
            showInputMessage=True,
        )
        cell_range = f"{letter}2:{letter}{max_row}"
        dv.add(cell_range)
        ws.add_data_validation(dv)
        validations_added += 1

        # Light green background for enum columns
        for row in range(2, max_row + 1):
            cell = ws[f"{letter}{row}"]
            if col_name in step2_cols:
                cell.fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
            elif col_name in step3_cols:
                cell.fill = PatternFill(start_color="D6DCE4", end_color="D6DCE4", fill_type="solid")
            else:
                cell.fill = enum_fill

    print(f"   Added {validations_added} dropdown validations")

    # Auto-width columns (approximate)
    for col_idx, cell in enumerate(ws[1], start=1):
        col_letter = get_column_letter(col_idx)
        header_len = len(str(cell.value)) if cell.value else 8
        ws.column_dimensions[col_letter].width = min(max(header_len + 4, 12), 35)

    # Freeze top row + first 3 columns (NPI, Name, DBA)
    ws.freeze_panes = "D2"

    # Auto-filter
    ws.auto_filter.ref = ws.dimensions

    wb.save(XLSX)
    print(f"✅ Excel saved with dropdowns: {XLSX.name}")

    # ── 4. Print enum reference ─────────────────────────────────────────
    print(f"\n{'=' * 65}")
    print("  ENUM REFERENCE — Allowed Values Per Column")
    print(f"{'=' * 65}")
    for col_name, spec in ENUM_DEFINITIONS.items():
        vals = [v if v else '(blank)' for v in spec["values"]]
        default = spec["default"] if spec["default"] else "(blank)"
        print(f"\n  📋 {col_name}")
        print(f"     Default: {default}")
        print(f"     Allowed: {' | '.join(vals)}")

    print(f"\n{'=' * 65}")
    print(f"  ✅ DONE — {len(df):,} rows, {len(df.columns)} columns")
    print(f"     {validations_added} enum columns with Excel dropdowns")
    print(f"     Color coding: 🟠 Step 2 (Calling)  🔵 Step 3 (AI)  🟢 Flags")
    print(f"{'=' * 65}\n")


if __name__ == "__main__":
    main()

