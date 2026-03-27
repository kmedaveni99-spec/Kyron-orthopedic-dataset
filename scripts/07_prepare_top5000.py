#!/usr/bin/env python3
"""Prepare deduped Deliverable 1 exports and a top-5000 subset for calling."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

try:
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    load_workbook = None
    Alignment = Border = Font = PatternFill = Side = get_column_letter = None
    HAS_OPENPYXL = False


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "data" / "output"
FULL_CSV = OUT_DIR / "orthopedic_practices_deliverable1.csv"
SIMPLE_CSV = OUT_DIR / "orthopedic_practices_deliverable1_simple.csv"

DEDUPED_FULL_CSV = OUT_DIR / "orthopedic_practices_deliverable1_deduped.csv"
DEDUPED_FULL_XLSX = OUT_DIR / "orthopedic_practices_deliverable1_deduped.xlsx"
TOP5000_FULL_CSV = OUT_DIR / "orthopedic_practices_deliverable1_top5000.csv"
TOP5000_FULL_XLSX = OUT_DIR / "orthopedic_practices_deliverable1_top5000.xlsx"
TOP5000_SIMPLE_CSV = OUT_DIR / "orthopedic_practices_deliverable1_simple_top5000.csv"
TOP5000_SIMPLE_XLSX = OUT_DIR / "orthopedic_practices_deliverable1_simple_top5000.xlsx"
TOP5000_GUIDE = OUT_DIR / "DELIVERABLE1_TOP5000_NEXT_STEPS.md"

TOP_N = 5000


def norm_text(value: str) -> str:
    value = value.strip().upper()
    value = re.sub(r"\s+", " ", value)
    return value


def build_dedupe_key(df: pd.DataFrame) -> pd.Series:
    org = df["Organization Name"].fillna("").map(norm_text)
    addr1 = df["Practice Address Line 1"].fillna("").map(norm_text)
    city = df["Practice City"].fillna("").map(norm_text)
    state = df["Practice State"].fillna("").map(norm_text)
    return org + "|" + addr1 + "|" + city + "|" + state


def style_workbook(path: Path) -> None:
    if not HAS_OPENPYXL:
        return

    wb = load_workbook(path)
    ws = wb.active

    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    helper_fill = PatternFill(start_color="E2F0D9", end_color="E2F0D9", fill_type="solid")
    call_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    helper_cols = {"Call Queue", "Priority Reason", "Recommended Next Step"}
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
        width = min(max(len(str(cell.value)) + 4, 12), 36)
        ws.column_dimensions[letter].width = width

    for col_name in helper_cols:
        if col_name in col_lookup:
            for row in range(2, ws.max_row + 1):
                ws.cell(row=row, column=col_lookup[col_name]).fill = helper_fill

    for col_name in call_cols:
        if col_name in col_lookup:
            for row in range(2, ws.max_row + 1):
                ws.cell(row=row, column=col_lookup[col_name]).fill = call_fill

    ws.freeze_panes = "G2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def write_guide(df: pd.DataFrame) -> None:
    tier_counts = df["Priority Tier"].value_counts().sort_index() if "Priority Tier" in df.columns else {}
    content = [
        "# Deliverable 1 Top 5000 — Next Steps",
        "",
        "## Recommended working file",
        "",
        "Open `orthopedic_practices_deliverable1_simple_top5000.xlsx`.",
        "",
        "This file is:",
        f"- limited to the top {TOP_N:,} ranked records",
        "- deduped at the practice-location level",
        "- ready for Step 2 manual calling",
        "",
        "## Dedupe rule used",
        "",
        "One row was kept per normalized:",
        "- organization name",
        "- practice address line 1",
        "- city",
        "- state",
        "",
        "When duplicates existed, the highest-ranked row was kept.",
        "",
        "## Working order",
        "",
        "1. Start with `Batch 1 - Start here` / `Tier 1`.",
        "2. Use `Main Phone`.",
        "3. Fill only the Step 2 columns during calls.",
        "4. Move to Tier 2 after Tier 1 coverage is sufficient.",
        "",
        f"## Snapshot: {len(df):,} rows",
    ]
    for tier, count in getattr(tier_counts, "items", lambda: [])():
        content.append(f"- {tier}: {count:,}")
    TOP5000_GUIDE.write_text("\n".join(content) + "\n", encoding="utf-8")


def main() -> None:
    print("=" * 72)
    print("  PREPARING DEDUPED TOP-5000 DELIVERABLE")
    print("=" * 72)

    full = pd.read_csv(FULL_CSV, dtype=str).fillna("")
    simple = pd.read_csv(SIMPLE_CSV, dtype=str).fillna("") if SIMPLE_CSV.exists() else None

    full["_rank_num"] = pd.to_numeric(full["Call Priority Rank"], errors="coerce")
    full["_dedupe_key"] = build_dedupe_key(full)
    full = full.sort_values(["_rank_num", "Organization Name", "NPI"], na_position="last").reset_index(drop=True)

    before = len(full)
    dup_groups = int(full.duplicated(subset=["_dedupe_key"], keep=False).sum())
    deduped = full.drop_duplicates(subset=["_dedupe_key"], keep="first").copy()
    removed = before - len(deduped)

    deduped = deduped.drop(columns=["_dedupe_key"])
    deduped["Call Priority Rank"] = range(1, len(deduped) + 1)

    top5000 = deduped.head(TOP_N).copy().reset_index(drop=True)
    top5000["Call Priority Rank"] = range(1, len(top5000) + 1)

    deduped_export = deduped.drop(columns=["_rank_num"])
    top5000_export = top5000.drop(columns=["_rank_num"])

    deduped_export.to_csv(DEDUPED_FULL_CSV, index=False, encoding="utf-8")
    deduped_export.to_excel(DEDUPED_FULL_XLSX, index=False, engine="openpyxl")

    top5000_export.to_csv(TOP5000_FULL_CSV, index=False, encoding="utf-8")
    top5000_export.to_excel(TOP5000_FULL_XLSX, index=False, engine="openpyxl")

    if simple is not None and "NPI" in simple.columns:
        top_npis = set(top5000["NPI"])
        simple["_rank_num"] = pd.to_numeric(simple.get("Priority Rank", ""), errors="coerce")
        simple_top5000 = simple[simple["NPI"].isin(top_npis)].copy()
        simple_top5000 = simple_top5000.sort_values(["_rank_num", "Practice Name"], na_position="last").drop(columns=["_rank_num"])
    else:
        simple_top5000 = top5000.copy()

    simple_top5000.to_csv(TOP5000_SIMPLE_CSV, index=False, encoding="utf-8")
    simple_top5000.to_excel(TOP5000_SIMPLE_XLSX, index=False, engine="openpyxl")
    write_guide(simple_top5000)

    for xlsx in [DEDUPED_FULL_XLSX, TOP5000_FULL_XLSX, TOP5000_SIMPLE_XLSX]:
        style_workbook(xlsx)

    print(f"Original rows:                 {before:,}")
    print(f"Rows in duplicate groups:      {dup_groups:,}")
    print(f"Rows removed by dedupe:        {removed:,}")
    print(f"Deduped rows remaining:        {len(deduped):,}")
    print(f"Top {TOP_N:,} rows exported:       {len(top5000):,}")
    print()
    print(f"✅ {DEDUPED_FULL_CSV.name}")
    print(f"✅ {DEDUPED_FULL_XLSX.name}")
    print(f"✅ {TOP5000_FULL_CSV.name}")
    print(f"✅ {TOP5000_FULL_XLSX.name}")
    print(f"✅ {TOP5000_SIMPLE_CSV.name}")
    print(f"✅ {TOP5000_SIMPLE_XLSX.name}")
    print(f"✅ {TOP5000_GUIDE.name}")
    print(f"\n{'=' * 72}")
    print("  DONE — deduped and top-5000 deliverables are ready")
    print(f"{'=' * 72}\n")


if __name__ == '__main__':
    main()

