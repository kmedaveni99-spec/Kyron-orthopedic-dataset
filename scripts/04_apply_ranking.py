#!/usr/bin/env python3
"""
===============================================================================
RANKING STRATEGY + COLUMN CLEANUP — Deliverable 1 Enhancement
===============================================================================

RANKING: Composite "Call Priority Score" (0-100) based on 7 weighted signals,
then bucketed into tiers. Higher score = call first.

SCORING WEIGHTS (total 100 points):
  ┌──────────────────────────────────────────────────────────────────┐
  │  Signal                        │ Max Pts │ Why                   │
  ├──────────────────────────────────────────────────────────────────┤
  │ 1. Ortho is primary taxonomy   │   25    │ True ortho practice   │
  │ 2. Not a shared/HQ phone       │   20    │ Reachable direct line │
  │ 3. Multi-office (larger org)   │   15    │ Bigger = more likely  │
  │                                │         │ to have AI/IVR system │
  │ 4. Recently updated (2024+)    │   10    │ Current data = valid  │
  │                                │         │ phone number          │
  │ 5. Has direct practice phone   │   10    │ Not a fallback number │
  │ 6. Not a subpart               │   10    │ Main org = main line  │
  │ 7. Multiple ortho subspecialties│  10    │ Dedicated ortho group │
  └──────────────────────────────────────────────────────────────────┘

TIERS:
  Tier 1 (75-100): Call first — high-confidence ortho practices with unique,
                    direct phone numbers and recent data.
  Tier 2 (50-74):  Call second — solid practices, minor data concerns.
  Tier 3 (25-49):  Call if time — may be multi-specialty clinics or stale data.
  Tier 4 (0-24):   Low priority — shared phones, subparts, non-ortho primary.

GEOGRAPHIC DIVERSITY:
  Within each tier, practices are round-robin sorted by state so you get
  nationwide coverage even if you only call Tier 1.

ALSO:
  - Drops the empty DBA column
  - Adds: Call Priority Score, Call Priority Tier, Call Priority Rank
===============================================================================
"""

import pandas as pd
from datetime import datetime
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

ORTHO_CODES = frozenset({
    "207X00000X", "207XS0114X", "207XS0106X", "207XS0117X",
    "207XX0004X", "207XX0801X", "207XP3100X", "207XX0005X", "207XX0900X",
})

STEP2_COLUMNS = [
    "Call Status", "Call Date", "Call Time",
    "Cat A: Follow-up During Hours", "Cat B: New Patient During Hours",
    "Cat C: Follow-up After Hours", "Cat D: New Patient After Hours",
    "Phone Tree Depth", "Phone Tree Notes",
    "Scheduling System Type", "Scheduling Notes",
]

STEP3_COLUMNS = [
    "AI System Detected", "AI System Name (if known)",
    "AI Failure Mode", "AI Failure Notes", "AI Failure Category",
]


def parse_date(d):
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(d, fmt)
        except Exception:
            continue
    return None


def ensure_columns(df, columns, default=""):
    for col in columns:
        if col not in df.columns:
            df[col] = default
    return df


def yes_no(flag):
    return "Yes" if flag else "No"


def choose_main_phone(row):
    formatted = row.get("Best Phone (Formatted)", "").strip()
    raw = row.get("Best Phone", "").strip()
    if formatted:
        return formatted
    if len(raw) == 10 and raw.isdigit():
        return f"({raw[:3]}) {raw[3:6]}-{raw[6:]}"
    return raw


def phone_source(row):
    if row.get("Practice Phone", "").strip():
        return "Direct practice line"
    if row.get("Mailing Phone", "").strip():
        return "Mailing phone fallback"
    if row.get("Auth Official Phone", "").strip():
        return "Authorized official fallback"
    return "Best available phone"


def priority_reason(row):
    reasons = []
    if row.get("Primary Taxonomy Code", "") in ORTHO_CODES:
        reasons.append("primary specialty is orthopedic")
    if row.get("Practice Phone", "").strip():
        reasons.append("direct practice phone available")
    if row.get("Phone Shared Flag", "") != "Shared":
        reasons.append("phone appears unique")

    offices_raw = row.get("Num Offices (Est)", "").strip()
    offices = int(offices_raw) if offices_raw.isdigit() else 1
    if offices > 1:
        reasons.append(f"{offices} estimated offices")

    if row.get("Matched Ortho Taxonomy Codes", "").count(",") >= 1:
        reasons.append("multiple ortho subspecialties")
    if row.get("Phone Shared Flag", "") == "Shared":
        reasons.append("shared phone may route centrally")
    if row.get("Address Flag", "") == "PO Box":
        reasons.append("PO Box address flagged")

    return "; ".join(reasons[:4]) if reasons else "meets orthopedic practice filter"


def next_step(row):
    if row.get("Call Status", "") and row.get("Call Status", "") != "Not Called":
        return "Review existing call notes before making another call"

    tier = row.get("Call Priority Tier", "")
    if tier == "Tier 1":
        return "Call first and capture Cat A-D behavior"
    if tier == "Tier 2":
        return "Call after Tier 1 coverage"
    if tier == "Tier 3":
        return "Call if time remains"
    if tier == "Tier 4":
        return "Low priority; call last"
    return "Review manually"


def queue_label(tier):
    return {
        "Tier 1": "Batch 1 - Start here",
        "Tier 2": "Batch 2 - After Tier 1",
        "Tier 3": "Batch 3 - If time remains",
        "Tier 4": "Batch 4 - Lowest priority",
    }.get(tier, "Review manually")


def main():
    print("=" * 65)
    print("  APPLYING RANKING STRATEGY + COLUMN CLEANUP")
    print("=" * 65)

    df = pd.read_csv(CSV, dtype=str).fillna("")
    df = ensure_columns(df, STEP2_COLUMNS + STEP3_COLUMNS)
    print(f"\n  Loaded: {len(df):,} rows, {len(df.columns)} columns")

    # ── 1. DROP EMPTY DBA COLUMN ────────────────────────────────────────
    if "DBA Name" in df.columns:
        non_empty_mask = pd.Series(df["DBA Name"].str.strip().ne(""), index=df.index)
        non_empty = int(non_empty_mask.sum())
        if non_empty == 0:
            df.drop(columns=["DBA Name"], inplace=True)
            print(f"\n1. Dropped 'DBA Name' column (was 100% empty)")
        else:
            print(f"\n1. Kept 'DBA Name' column ({non_empty:,} non-empty values)")

    # ── 2. COMPUTE CALL PRIORITY SCORE ──────────────────────────────────
    print("\n2. Computing Call Priority Score (0-100)...\n")

    score = pd.Series(0, index=df.index, dtype=int)

    # Signal 1: Primary taxonomy is ortho (+25)
    is_ortho = df["Primary Taxonomy Code"].isin(ORTHO_CODES)
    score += is_ortho.astype(int) * 25
    print(f"   +25  Ortho as primary taxonomy:     {is_ortho.sum():>6,} practices")

    # Signal 2: Not a shared/HQ phone (+20)
    not_shared = pd.Series(df["Phone Shared Flag"].ne("Shared"), index=df.index)
    score += not_shared.astype(int) * 20
    print(f"   +20  Unique (non-shared) phone:     {not_shared.sum():>6,} practices")

    # Signal 3: Multi-office / larger org (+0 to +15 scaled)
    offices = df["Num Offices (Est)"].astype(int)
    # 1 office=0, 2-3=5, 4-9=10, 10+=15
    office_score = pd.Series(0, index=df.index)
    office_score[offices.between(2, 3)] = 5
    office_score[offices.between(4, 9)] = 10
    office_score[offices >= 10] = 15
    score += office_score
    print(f"   +15  Multi-office (4+ locations):   {(offices >= 4).sum():>6,} practices")
    print(f"    +5  Small multi (2-3 locations):    {offices.between(2,3).sum():>6,} practices")

    # Signal 4: Recently updated — 2024+ (+10)
    dates = df["Last Update Date"].apply(parse_date)
    recent = dates >= datetime(2024, 1, 1)
    recent = recent.fillna(False)
    score += recent.astype(int) * 10
    print(f"   +10  Updated 2024+:                 {recent.sum():>6,} practices")

    # Signal 5: Has direct practice phone, not fallback (+10)
    has_direct = pd.Series(df["Practice Phone"].str.strip().ne(""), index=df.index)
    score += has_direct.astype(int) * 10
    print(f"   +10  Direct practice phone:         {has_direct.sum():>6,} practices")

    # Signal 6: Not a subpart (+10)
    not_sub = pd.Series(df["Is Organization Subpart"].ne("Y"), index=df.index)
    score += not_sub.astype(int) * 10
    print(f"   +10  Main org (not subpart):        {not_sub.sum():>6,} practices")

    # Signal 7: Multiple ortho subspecialties (+10)
    multi_tax = df["Matched Ortho Taxonomy Codes"].str.contains(",", na=False)
    score += multi_tax.astype(int) * 10
    print(f"   +10  Multiple ortho specialties:    {multi_tax.sum():>6,} practices")

    # Penalty: PO Box address (-10)
    is_po = pd.Series(df["Address Flag"].eq("PO Box"), index=df.index)
    score -= is_po.astype(int) * 10
    print(f"   -10  PO Box address (penalty):      {is_po.sum():>6,} practices")

    df["Call Priority Score"] = score

    # ── 3. ASSIGN TIERS ────────────────────────────────────────────────
    print("\n3. Assigning priority tiers...")

    def tier_label(s):
        if s >= 75:
            return "Tier 1"
        elif s >= 50:
            return "Tier 2"
        elif s >= 25:
            return "Tier 3"
        else:
            return "Tier 4"

    df["Call Priority Tier"] = df["Call Priority Score"].apply(tier_label)

    tier_counts = df["Call Priority Tier"].value_counts().sort_index()
    for tier, cnt in tier_counts.items():
        avg = df.loc[df["Call Priority Tier"] == tier, "Call Priority Score"].mean()
        print(f"   {tier}: {cnt:>6,} practices  (avg score: {avg:.0f})")

    # ── 4. GEO-DIVERSE RANKING WITHIN TIERS ────────────────────────────
    print("\n4. Applying geographic-diverse ranking within tiers...")

    # Within each tier, round-robin by state for geographic diversity
    # Sort by tier, then within tier, interleave states
    df["_tier_num"] = df["Call Priority Tier"].str[-1].astype(int)

    ranked_parts = []
    for tier_num in sorted(df["_tier_num"].unique()):
        tier_df = df[df["_tier_num"] == tier_num].copy()
        # Sort by score descending within tier
        tier_df = tier_df.sort_values("Call Priority Score", ascending=False)
        # Assign a within-state sequence number for round-robin
        tier_df["_state_seq"] = tier_df.groupby("Practice State").cumcount()
        # Sort by sequence (round-robin), then state alphabetical
        tier_df = tier_df.sort_values(
            ["_state_seq", "Practice State", "Call Priority Score"],
            ascending=[True, True, False]
        )
        ranked_parts.append(tier_df)

    df = pd.concat(ranked_parts, ignore_index=True)
    df["Call Priority Rank"] = range(1, len(df) + 1)
    df.drop(columns=["_tier_num", "_state_seq"], inplace=True)

    # ── 4B. Add user-friendly helper columns ───────────────────────────
    print("\n4B. Adding user-friendly handoff columns...")
    df["Main Phone"] = df.apply(choose_main_phone, axis=1)
    df["Phone Source"] = df.apply(phone_source, axis=1)
    direct_phone_mask = pd.Series(df["Practice Phone"].str.strip().ne(""), index=df.index)
    shared_phone_mask = pd.Series(df["Phone Shared Flag"].eq("Shared"), index=df.index)
    df["Direct Practice Phone?"] = direct_phone_mask.map(yes_no)
    df["Shared Phone?"] = shared_phone_mask.map(yes_no)
    df["Priority Reason"] = df.apply(priority_reason, axis=1)
    df["Recommended Next Step"] = df.apply(next_step, axis=1)
    df["Call Queue"] = df["Call Priority Tier"].map(queue_label).fillna("Review manually")

    # Show top state coverage in first 100 calls
    top100_states = df.head(100)["Practice State"].nunique()
    top200_states = df.head(200)["Practice State"].nunique()
    print(f"   First 100 calls cover {top100_states} states")
    print(f"   First 200 calls cover {top200_states} states")

    # ── 5. REORDER COLUMNS ─────────────────────────────────────────────
    print("\n5. Reordering columns (ranking up front)...")

    # Put ranking columns and key handoff fields right up front
    priority_cols = [
        "Call Priority Rank", "Call Priority Tier", "Call Priority Score",
        "Call Queue", "Priority Reason", "Recommended Next Step",
    ]

    core_cols = ["Organization Name", "NPI", "Main Phone", "Phone Source", "Direct Practice Phone?", "Shared Phone?"]
    loc_cols = [
        "Practice Address Line 1", "Practice Address Line 2",
        "Practice City", "Practice State", "Practice ZIP", "Address Flag",
    ]
    contact_cols = [
        "Best Phone", "Best Phone (Formatted)",
        "Practice Phone", "Practice Phone (Raw)", "Practice Fax",
        "Mailing Phone", "Auth Official Phone", "Phone Shared Flag",
    ]
    meta_cols = [
        "Primary Taxonomy Code", "Primary Taxonomy Description",
        "Matched Ortho Taxonomy Codes", "Num Offices (Est)",
        "Is Organization Subpart", "Parent Organization LBN",
        "Auth Official Last Name", "Auth Official First Name",
        "Enumeration Date", "Last Update Date",
    ]
    mail_cols = ["Mailing Address Line 1", "Mailing City", "Mailing State", "Mailing ZIP"]
    step2_cols = STEP2_COLUMNS
    step3_cols = STEP3_COLUMNS

    ordered = core_cols + priority_cols + loc_cols + contact_cols + meta_cols + mail_cols + step2_cols + step3_cols
    # Only include columns that exist
    ordered = [c for c in ordered if c in df.columns]
    # Add any remaining columns
    remaining = [c for c in df.columns if c not in ordered]
    df = df[ordered + remaining]

    # ── 6. SAVE CSV ─────────────────────────────────────────────────────
    df.to_csv(CSV, index=False, encoding="utf-8")
    print(f"\n✅ CSV saved: {CSV.name}")

    # ── 7. SAVE EXCEL WITH DROPDOWNS + CONDITIONAL FORMATTING ──────────
    print("\n6. Building Excel with ranking highlights...")

    df.to_excel(XLSX, index=False, engine="openpyxl")

    if not HAS_OPENPYXL:
        print("   ⚠️  openpyxl not available — saved without formatting")
    else:
        wb = load_workbook(XLSX)
        ws = wb.active

        # Column map
        col_map = {}
        for idx, cell in enumerate(ws[1], start=1):
            col_map[cell.value] = (idx, get_column_letter(idx))

        max_row = ws.max_row

        # Header styling
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=10)
        thin_border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin"),
        )

        # Tier colors
        tier_fills = {
            "Tier 1": PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"),  # green
            "Tier 2": PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"),  # yellow
            "Tier 3": PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid"),  # orange
            "Tier 4": PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"),  # red
        }

        step2_header_fill = PatternFill(start_color="C65911", end_color="C65911", fill_type="solid")
        step3_header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        rank_header_fill = PatternFill(start_color="548235", end_color="548235", fill_type="solid")

        step2_set = set(step2_cols)
        step3_set = set(step3_cols)
        priority_set = set(priority_cols)

        # Style headers
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
            cell.border = thin_border
            if cell.value in step2_set:
                cell.fill = step2_header_fill
            elif cell.value in step3_set:
                cell.fill = step3_header_fill
            elif cell.value in priority_set:
                cell.fill = rank_header_fill

        # Color tier column cells
        if "Call Priority Tier" in col_map:
            tier_col_idx = col_map["Call Priority Tier"][0]
            for row in range(2, max_row + 1):
                cell = ws.cell(row=row, column=tier_col_idx)
                tier_val = cell.value
                if tier_val in tier_fills:
                    cell.fill = tier_fills[tier_val]
                    cell.font = Font(bold=True)

        # Enum dropdowns
        ENUM_DEFS = {
            "Call Status": ["Not Called", "Called", "Unreachable", "Wrong Number", "Disconnected"],
            "Cat A: Follow-up During Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
            "Cat B: New Patient During Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
            "Cat C: Follow-up After Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
            "Cat D: New Patient After Hours": ["Human", "AI", "Voicemail", "No Answer", "N/A"],
            "Scheduling System Type": ["Human Only", "AI Only", "Hybrid", "Voicemail Only", "IVR Only", "N/A"],
            "Phone Tree Depth": ["0", "1", "2", "3", "4", "5+"],
            "AI System Detected": ["Yes", "No"],
            "AI Failure Category": [
                "Routing Failure", "Comprehension Failure", "Hang/Disconnect",
                "Infinite Loop", "Wrong Info", "No Escalation Path",
                "Language Barrier", "Other",
            ],
            "Call Priority Tier": ["Tier 1", "Tier 2", "Tier 3", "Tier 4"],
            "Address Flag": ["PO Box"],
            "Phone Shared Flag": ["Shared"],
            "Is Organization Subpart": ["Y", "N"],
        }

        validations_added = 0
        for col_name, allowed in ENUM_DEFS.items():
            if col_name not in col_map:
                continue
            _, letter = col_map[col_name]
            formula = '"' + ",".join(allowed) + '"'
            dv = DataValidation(
                type="list", formula1=formula, allow_blank=True,
                showDropDown=False, showErrorMessage=True,
                errorTitle="Invalid Value",
                error=f"Allowed: {', '.join(allowed)}",
                promptTitle=col_name,
                prompt=f"Choose: {', '.join(allowed)}",
                showInputMessage=True,
            )
            dv.add(f"{letter}2:{letter}{max_row}")
            ws.add_data_validation(dv)
            validations_added += 1

        # Column widths
        for col_idx, cell in enumerate(ws[1], start=1):
            letter = get_column_letter(col_idx)
            hlen = len(str(cell.value)) if cell.value else 8
            ws.column_dimensions[letter].width = min(max(hlen + 4, 12), 35)

        # Freeze panes: key calling context visible
        ws.freeze_panes = "G2"
        ws.auto_filter.ref = ws.dimensions

        wb.save(XLSX)
        print(f"   Added {validations_added} dropdown validations")
        print(f"   Tier colors: 🟢 Tier 1  🟡 Tier 2  🟠 Tier 3  🔴 Tier 4")

    print(f"\n✅ Excel saved: {XLSX.name}")

    # ── SUMMARY ─────────────────────────────────────────────────────────
    print(f"\n{'=' * 65}")
    print("  RANKING SUMMARY")
    print(f"{'=' * 65}")
    print(f"\n  Total practices:  {len(df):,}")
    print(f"  Columns:          {len(df.columns)}")
    print(f"\n  Tier Distribution:")
    for tier, cnt in df["Call Priority Tier"].value_counts().sort_index().items():
        pct = cnt / len(df) * 100
        bar = "█" * int(pct / 2)
        print(f"    {tier}:  {cnt:>6,}  ({pct:4.1f}%)  {bar}")

    print(f"\n  Score Distribution:")
    print(f"    Min:    {df['Call Priority Score'].astype(int).min()}")
    print(f"    Max:    {df['Call Priority Score'].astype(int).max()}")
    print(f"    Mean:   {df['Call Priority Score'].astype(int).mean():.1f}")
    print(f"    Median: {df['Call Priority Score'].astype(int).median():.0f}")

    print(f"\n  Geographic Diversity (by rank position):")
    for n in [50, 100, 200, 500]:
        st = df.head(n)["Practice State"].nunique()
        print(f"    First {n:>4} calls → {st:>2} states")

    print(f"\n  Top 10 Ranked Practices:")
    show = ["Call Priority Rank", "Call Priority Tier", "Call Priority Score",
            "Organization Name", "Practice City", "Practice State",
            "Best Phone (Formatted)", "Num Offices (Est)"]
    show = [c for c in show if c in df.columns]
    print(df[show].head(10).to_string(index=False))

    print(f"\n{'=' * 65}")
    print(f"  ✅ DONE — Ranked, cleaned, and ready for calling")
    print(f"{'=' * 65}\n")


if __name__ == "__main__":
    main()

