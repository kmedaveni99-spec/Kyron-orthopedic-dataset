#!/usr/bin/env python3
"""Build a simplified, handoff-friendly Deliverable 1 file and quick guide."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

try:
	from openpyxl import load_workbook
	from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
	from openpyxl.utils import get_column_letter
	HAS_OPENPYXL = True
except ImportError:
	HAS_OPENPYXL = False


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "output"
SRC_CSV = DATA_DIR / "orthopedic_practices_deliverable1.csv"
OUT_CSV = DATA_DIR / "orthopedic_practices_deliverable1_simple.csv"
OUT_XLSX = DATA_DIR / "orthopedic_practices_deliverable1_simple.xlsx"
OUT_GUIDE = DATA_DIR / "DELIVERABLE1_NEXT_STEPS.md"


def build_simple_df(df: pd.DataFrame) -> pd.DataFrame:
	keep = [
		"Call Priority Rank",
		"Call Priority Tier",
		"Call Priority Score",
		"Call Queue",
		"Organization Name",
		"Main Phone",
		"Phone Source",
		"Practice Address Line 1",
		"Practice Address Line 2",
		"Practice City",
		"Practice State",
		"Practice ZIP",
		"Priority Reason",
		"Recommended Next Step",
		"Num Offices (Est)",
		"Primary Taxonomy Description",
		"NPI",
		"Call Status",
		"Call Date",
		"Call Time",
		"Cat A: Follow-up During Hours",
		"Cat B: New Patient During Hours",
		"Cat C: Follow-up After Hours",
		"Cat D: New Patient After Hours",
		"Scheduling System Type",
		"Phone Tree Depth",
		"Phone Tree Notes",
		"Scheduling Notes",
	]
	keep = [c for c in keep if c in df.columns]
	simple = df[keep].copy()
	simple = simple.rename(columns={
		"Call Priority Rank": "Priority Rank",
		"Call Priority Tier": "Priority Tier",
		"Call Priority Score": "Priority Score",
		"Organization Name": "Practice Name",
		"Practice Address Line 1": "Address Line 1",
		"Practice Address Line 2": "Address Line 2",
		"Practice City": "City",
		"Practice State": "State",
		"Practice ZIP": "ZIP",
		"Num Offices (Est)": "Estimated Offices",
		"Primary Taxonomy Description": "Primary Specialty",
	})
	return simple


def write_guide(df: pd.DataFrame) -> None:
	tier_counts = df["Priority Tier"].value_counts().sort_index() if "Priority Tier" in df.columns else {}
	content = [
		"# Deliverable 1 — Next Steps",
		"",
		"## Start here",
		"",
		"Open `orthopedic_practices_deliverable1_simple.xlsx`.",
		"",
		"Work in this order:",
		"1. Start with `Batch 1 - Start here` / `Tier 1` rows.",
		"2. Call the `Main Phone`.",
		"3. Fill in the Step 2 columns only.",
		"4. Move to Tier 2 after enough Tier 1 coverage.",
		"",
		"## What to fill during Step 2",
		"",
		"- `Call Status`",
		"- `Cat A: Follow-up During Hours`",
		"- `Cat B: New Patient During Hours`",
		"- `Cat C: Follow-up After Hours`",
		"- `Cat D: New Patient After Hours`",
		"- `Scheduling System Type`",
		"- `Phone Tree Depth`",
		"- `Phone Tree Notes`",
		"- `Scheduling Notes`",
		"",
		"## Ethical reminders",
		"",
		"- No autodialers, prerecorded audio, or AI callers.",
		"- Identify yourself truthfully if asked.",
		"- Do not claim affiliation with any company.",
		"- Do not actually book an appointment.",
		"",
		f"## Snapshot: {len(df):,} rows",
	]
	for tier, cnt in getattr(tier_counts, "items", lambda: [])():
		content.append(f"- {tier}: {cnt:,}")
	OUT_GUIDE.write_text("\n".join(content) + "\n", encoding="utf-8")


def style_workbook(path: Path) -> None:
	if not HAS_OPENPYXL:
		return

	wb = load_workbook(path)
	ws = wb.active

	header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
	header_font = Font(color="FFFFFF", bold=True)
	call_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
	helper_fill = PatternFill(start_color="E2F0D9", end_color="E2F0D9", fill_type="solid")
	border = Border(left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin"))

	call_cols = {
		"Call Status", "Call Date", "Call Time",
		"Cat A: Follow-up During Hours", "Cat B: New Patient During Hours",
		"Cat C: Follow-up After Hours", "Cat D: New Patient After Hours",
		"Scheduling System Type", "Phone Tree Depth", "Phone Tree Notes", "Scheduling Notes",
	}
	helper_cols = {"Call Queue", "Priority Reason", "Recommended Next Step"}

	for idx, cell in enumerate(ws[1], start=1):
		cell.fill = header_fill
		cell.font = header_font
		cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
		cell.border = border
		if cell.value in helper_cols:
			cell.fill = PatternFill(start_color="548235", end_color="548235", fill_type="solid")
		elif cell.value in call_cols:
			cell.fill = PatternFill(start_color="C65911", end_color="C65911", fill_type="solid")
		letter = get_column_letter(idx)
		width = min(max(len(str(cell.value)) + 4, 12), 34)
		ws.column_dimensions[letter].width = width

	col_lookup = {cell.value: i + 1 for i, cell in enumerate(ws[1])}
	for col_name in helper_cols:
		if col_name in col_lookup:
			for row in range(2, ws.max_row + 1):
				ws.cell(row=row, column=col_lookup[col_name]).fill = helper_fill
	for col_name in call_cols:
		if col_name in col_lookup:
			for row in range(2, ws.max_row + 1):
				ws.cell(row=row, column=col_lookup[col_name]).fill = call_fill

	ws.freeze_panes = "F2"
	ws.auto_filter.ref = ws.dimensions
	wb.save(path)


def main() -> None:
	print("=" * 72)
	print("  BUILDING SIMPLIFIED DELIVERABLE 1")
	print("=" * 72)

	df = pd.read_csv(SRC_CSV, dtype=str).fillna("")
	simple = build_simple_df(df)
	simple.to_csv(OUT_CSV, index=False, encoding="utf-8")
	simple.to_excel(OUT_XLSX, index=False, engine="openpyxl")
	write_guide(simple)
	style_workbook(OUT_XLSX)

	print(f"✅ Simple CSV saved:  {OUT_CSV.name}")
	print(f"✅ Simple Excel saved: {OUT_XLSX.name}")
	print(f"✅ Guide saved:        {OUT_GUIDE.name}")
	print(f"Rows: {len(simple):,}  |  Columns: {len(simple.columns)}")


if __name__ == "__main__":
	main()

