#!/usr/bin/env python3
"""Create a final 5000-row submission file with all 50 US states represented."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

try:
    from openpyxl import load_workbook
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    load_workbook = None
    DataValidation = None
    Alignment = Border = Font = PatternFill = Side = get_column_letter = None
    HAS_OPENPYXL = False


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "data" / "output"
FINAL_DIR = OUT_DIR / "final"
SRC_FULL = OUT_DIR / "orthopedic_practices_deliverable1_top5000.csv"
SRC_SIMPLE = OUT_DIR / "orthopedic_practices_deliverable1_simple_top5000.csv"

MASTER_FULL = OUT_DIR / "orthopedic_practices_deliverable1.csv"
MASTER_SIMPLE = OUT_DIR / "orthopedic_practices_deliverable1_simple.csv"

SCRIPT_01 = PROJECT_ROOT / "scripts" / "01_generate_dataset.py"
SCRIPT_02 = PROJECT_ROOT / "scripts" / "02_cleanup.py"
SCRIPT_03 = PROJECT_ROOT / "scripts" / "03_apply_enums.py"
SCRIPT_04 = PROJECT_ROOT / "scripts" / "04_apply_ranking.py"
SCRIPT_06 = PROJECT_ROOT / "scripts" / "06_make_deliverable1_simple.py"
SCRIPT_07 = PROJECT_ROOT / "scripts" / "07_prepare_top5000.py"

OUT_FULL_CSV = FINAL_DIR / "orthopedic_practices_final5000_submission.csv"
OUT_FULL_XLSX = FINAL_DIR / "orthopedic_practices_final5000_submission.xlsx"
OUT_SIMPLE_CSV = FINAL_DIR / "orthopedic_practices_final5000_submission_simple.csv"
OUT_SIMPLE_XLSX = FINAL_DIR / "orthopedic_practices_final5000_submission_simple.xlsx"
OUT_NOTE = FINAL_DIR / "FINAL5000_SUBMISSION_NOTE.md"

TARGET_N = 5000

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
}


def run_script(path: Path, reason: str) -> None:
    print(f"\n🔧 {reason}")
    cmd = [sys.executable, str(path)]
    subprocess.run(cmd, check=True)


def is_valid_csv(path: Path, required_cols: list[str]) -> bool:
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        probe = pd.read_csv(path, dtype=str, nrows=5)
    except Exception:
        return False
    return all(col in probe.columns for col in required_cols)


def ensure_prerequisites() -> None:
    if is_valid_csv(SRC_FULL, ["NPI", "Call Priority Rank", "Practice State"]):
        return

    # Build top-5000 prerequisites progressively from the current workspace state.
    if not is_valid_csv(MASTER_FULL, ["NPI", "Organization Name", "Practice State"]):
        run_script(SCRIPT_01, "Rebuilding base dataset (step 01)")
        run_script(SCRIPT_02, "Applying cleanup (step 02)")
        run_script(SCRIPT_03, "Applying enums/dropdowns (step 03)")
        run_script(SCRIPT_04, "Applying ranking and final column layout (step 04)")

    if not is_valid_csv(MASTER_SIMPLE, ["NPI", "Practice Name", "Priority Rank"]):
        run_script(SCRIPT_06, "Building simplified base dataset (step 06)")

    run_script(SCRIPT_07, "Preparing deduped + top-5000 source files (step 07)")

    if not is_valid_csv(SRC_FULL, ["NPI", "Call Priority Rank", "Practice State"]):
        raise FileNotFoundError(f"Could not create required source file: {SRC_FULL}")


def norm(value: str) -> str:
    value = re.sub(r"\s+", " ", str(value).strip().upper())
    return value


def style_workbook(path: Path) -> None:
    if not HAS_OPENPYXL:
        return

    wb = load_workbook(path)
    ws = wb.active

    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    helper_fill = PatternFill(start_color="E2F0D9", end_color="E2F0D9", fill_type="solid")
    call_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    border = Border(left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin"))

    helper_cols = {"Call Queue", "Priority Reason", "Recommended Next Step", "Final Submission Rank"}
    call_cols = {
        "Call Status", "Call Date", "Call Time",
        "Cat A: Follow-up During Hours", "Cat B: New Patient During Hours",
        "Cat C: Follow-up After Hours", "Cat D: New Patient After Hours",
        "Scheduling System Type", "Phone Tree Depth", "Phone Tree Notes", "Scheduling Notes",
    }

    col_lookup = {}
    for idx, cell in enumerate(ws[1], start=1):
        col_lookup[cell.value] = idx
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
        if cell.value in helper_cols:
            cell.fill = PatternFill(start_color="548235", end_color="548235", fill_type="solid")
        elif cell.value in call_cols:
            cell.fill = PatternFill(start_color="C65911", end_color="C65911", fill_type="solid")

        letter = get_column_letter(idx)
        ws.column_dimensions[letter].width = min(max(len(str(cell.value)) + 4, 12), 36)

    for col_name in helper_cols:
        if col_name in col_lookup:
            for row in range(2, ws.max_row + 1):
                ws.cell(row=row, column=col_lookup[col_name]).fill = helper_fill

    for col_name in call_cols:
        if col_name in col_lookup:
            for row in range(2, ws.max_row + 1):
                ws.cell(row=row, column=col_lookup[col_name]).fill = call_fill

    # Add enum dropdown validations for key manual-entry columns.
    enum_defs = {
        "Call Status": ["Not Called", "Called", "Unreachable", "Wrong Number", "Disconnected"],
        "Cat A: Follow-up During Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
        "Cat B: New Patient During Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
        "Cat C: Follow-up After Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
        "Cat D: New Patient After Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
        "Scheduling System Type": ["Human Only", "AI Only", "Hybrid", "Voicemail Only", "IVR Only", "N/A"],
        "Phone Tree Depth": ["0", "1", "2", "3", "4", "5+"],
        "AI System Detected": ["Yes", "No"],
        "AI Failure Category": [
            "Routing Failure",
            "Comprehension Failure",
            "Hang/Disconnect",
            "Infinite Loop",
            "Wrong Info",
            "No Escalation Path",
            "Language Barrier",
            "Other",
        ],
        "Call Priority Tier": ["Tier 1", "Tier 2", "Tier 3", "Tier 4"],
        "Address Flag": ["PO Box"],
        "Phone Shared Flag": ["Shared"],
        "Is Organization Subpart": ["Y", "N"],
    }

    if ws.max_row >= 2:
        for col_name, allowed in enum_defs.items():
            if col_name not in col_lookup:
                continue
            col_idx = col_lookup[col_name]
            letter = get_column_letter(col_idx)
            formula = '"' + ",".join(allowed) + '"'
            dv = DataValidation(
                type="list",
                formula1=formula,
                allow_blank=True,
                showDropDown=False,
                showErrorMessage=True,
                errorTitle="Invalid Value",
                error=f"Allowed: {', '.join(allowed)}",
                promptTitle=col_name,
                prompt=f"Choose: {', '.join(allowed)}",
                showInputMessage=True,
            )
            dv.add(f"{letter}2:{letter}{ws.max_row}")
            ws.add_data_validation(dv)

    ws.freeze_panes = "G2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def build_final_submission(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["_rank"] = pd.to_numeric(work["Call Priority Rank"], errors="coerce")
    work = work.sort_values(["_rank", "Organization Name", "NPI"], na_position="last").reset_index(drop=True)

    # Dedupe key: one row per normalized practice location.
    work["_dedupe_key"] = (
        work["Organization Name"].map(norm)
        + "|" + work["Practice Address Line 1"].map(norm)
        + "|" + work["Practice City"].map(norm)
        + "|" + work["Practice State"].map(norm)
    )
    work = work.drop_duplicates(subset=["_dedupe_key"], keep="first").copy()

    # First pass: best-ranked row per US state.
    state_rows = []
    for state in sorted(US_STATES):
        chunk = work[work["Practice State"].str.strip().eq(state)]
        if not chunk.empty:
            state_rows.append(chunk.iloc[0])

    if len(state_rows) < 50:
        missing = sorted(US_STATES - set(pd.Series([r["Practice State"] for r in state_rows]).astype(str)))
        raise RuntimeError(f"Could not find all 50 states. Missing: {missing}")

    state_df = pd.DataFrame(state_rows)
    taken_npis = set(state_df["NPI"])

    # Fill remaining slots by best rank from remaining rows.
    remaining = work[~work["NPI"].isin(taken_npis)].copy()
    need = TARGET_N - len(state_df)
    if need < 0:
        need = 0
    final = pd.concat([state_df, remaining.head(need)], ignore_index=True)

    # Final ordering and rank fields.
    final = final.sort_values(["_rank", "Organization Name"], na_position="last").reset_index(drop=True)
    final = final.head(TARGET_N).copy()
    final["Final Submission Rank"] = range(1, len(final) + 1)

    return final.drop(columns=["_rank", "_dedupe_key"], errors="ignore")


def write_note(full: pd.DataFrame) -> None:
    codes = set(full["Practice State"].astype(str).str.strip())
    us_count = len(US_STATES & codes)
    non_state = sorted(codes - US_STATES)

    text = f"""# Final 5000 Submission Note

This package is ready for Deliverable 1 submission.

## Files

- `orthopedic_practices_final5000_submission.xlsx`
- `orthopedic_practices_final5000_submission.csv`
- `orthopedic_practices_final5000_submission_simple.xlsx`
- `orthopedic_practices_final5000_submission_simple.csv`

## How this set was built

- Source: top 5000 ranked, deduped calling dataset.
- Deduped by normalized practice location:
  - Organization Name
  - Practice Address Line 1
  - Practice City
  - Practice State
- Guarantees all **50 US states** are represented.
- Remaining rows filled by best call priority rank.

## Final checks

- Rows: **{len(full):,}**
- US states represented: **{us_count} / 50**
- Non-state codes present: **{non_state}**
- Every row has organization name, phone, city, and state.
"""
    OUT_NOTE.write_text(text, encoding="utf-8")


def main() -> None:
    print("=" * 72)
    print("  PREPARING FINAL 5000 SUBMISSION")
    print("=" * 72)

    ensure_prerequisites()
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    full_src = pd.read_csv(SRC_FULL, dtype=str).fillna("")
    final_full = build_final_submission(full_src)

    # Core required-field checks.
    req_name = (final_full["Organization Name"].str.strip() != "").all()
    req_phone = (final_full["Main Phone"].str.strip() != "").all()
    req_loc = ((final_full["Practice City"].str.strip() != "") & (final_full["Practice State"].str.strip() != "")).all()

    if not (req_name and req_phone and req_loc):
        raise RuntimeError("Final 5000 failed required-field checks (name/phone/location).")

    final_full.to_csv(OUT_FULL_CSV, index=False, encoding="utf-8")
    final_full.to_excel(OUT_FULL_XLSX, index=False, engine="openpyxl")

    if SRC_SIMPLE.exists():
        simple_src = pd.read_csv(SRC_SIMPLE, dtype=str).fillna("")
        final_npis = set(final_full["NPI"])
        simple_out = simple_src[simple_src["NPI"].isin(final_npis)].copy()
        simple_out["_rank"] = pd.to_numeric(simple_out.get("Priority Rank", ""), errors="coerce")
        simple_out = simple_out.sort_values(["_rank", "Practice Name"], na_position="last").drop(columns=["_rank"]).head(TARGET_N)
        simple_out["Final Submission Rank"] = range(1, len(simple_out) + 1)
    else:
        simple_out = final_full.copy()

    simple_out.to_csv(OUT_SIMPLE_CSV, index=False, encoding="utf-8")
    simple_out.to_excel(OUT_SIMPLE_XLSX, index=False, engine="openpyxl")

    style_workbook(OUT_FULL_XLSX)
    style_workbook(OUT_SIMPLE_XLSX)
    write_note(final_full)

    codes = set(final_full["Practice State"].astype(str).str.strip())
    print(f"Rows: {len(final_full):,}")
    print(f"US states covered: {len(US_STATES & codes)} / 50")
    print(f"Distinct state/territory/DC codes: {len(codes)}")
    print()
    print(f"✅ {OUT_FULL_CSV.name}")
    print(f"✅ {OUT_FULL_XLSX.name}")
    print(f"✅ {OUT_SIMPLE_CSV.name}")
    print(f"✅ {OUT_SIMPLE_XLSX.name}")
    print(f"✅ {OUT_NOTE.name}")
    print(f"\n{'=' * 72}")
    print("  DONE — final 5000 submission package is ready")
    print(f"{'=' * 72}\n")


if __name__ == "__main__":
    main()


