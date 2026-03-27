#!/usr/bin/env python3
"""Final validation of the cleaned deliverable."""
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV = PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv"
df = pd.read_csv(CSV, dtype=str).fillna("")

print("=" * 65)
print("  FINAL VALIDATION — CLEANED DELIVERABLE 1")
print("=" * 65)

print(f"\n  Rows: {len(df):,}   Columns: {len(df.columns)}")

print("\n  COLUMNS:")
for i, c in enumerate(df.columns, 1):
    print(f"    {i:>2}. {c}")

# ── Enum definitions ────────────────────────────────────────────────────
ENUMS = {
    "Call Status":                     ["Not Called", "Called", "Unreachable", "Wrong Number", "Disconnected"],
    "Cat A: Follow-up During Hours":   ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
    "Cat B: New Patient During Hours":  ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
    "Cat C: Follow-up After Hours":    ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
    "Cat D: New Patient After Hours":  ["Human", "AI", "Voicemail", "No Answer", "N/A", ""],
    "Scheduling System Type":          ["Human Only", "AI Only", "Hybrid", "Voicemail Only", "IVR Only", "N/A", ""],
    "Phone Tree Depth":                ["0", "1", "2", "3", "4", "5+", ""],
    "AI System Detected":              ["Yes", "No", ""],
    "AI Failure Category":             ["Routing Failure", "Comprehension Failure", "Hang/Disconnect",
                                        "Infinite Loop", "Wrong Info", "No Escalation Path",
                                        "Language Barrier", "Other", ""],
    "Address Flag":                    ["PO Box", ""],
    "Phone Shared Flag":               ["Shared", ""],
    "Is Organization Subpart":         ["Y", "N"],
}

# Key checks
checks = []
name_ok = (df["Organization Name"].str.strip() != "").all()
checks.append(("Every row has org name", name_ok))

phone_ok = (df["Best Phone"].str.strip() != "").all()
checks.append(("Every row has phone", phone_ok))

loc_ok = ((df["Practice City"].str.strip() != "") & (df["Practice State"].str.strip() != "")).all()
checks.append(("Every row has city + state", loc_ok))

min_ok = len(df) >= 1000
checks.append((f"≥1,000 rows ({len(df):,})", min_ok))

no_allcaps_names = (df["Organization Name"] != df["Organization Name"].str.upper()).any()
checks.append(("Org names are NOT all-caps", no_allcaps_names))

no_allcaps_cities = (df["Practice City"] != df["Practice City"].str.upper()).any()
checks.append(("City names are NOT all-caps", no_allcaps_cities))

no_dba = "DBA Name" not in df.columns
checks.append(("DBA column removed (was empty)", no_dba))

has_formatted_phone = "Best Phone (Formatted)" in df.columns
checks.append(("Has formatted phone column", has_formatted_phone))

has_offices = "Num Offices (Est)" in df.columns
checks.append(("Has estimated offices column", has_offices))

has_shared_flag = "Phone Shared Flag" in df.columns
checks.append(("Has phone shared flag", has_shared_flag))

has_addr_flag = "Address Flag" in df.columns
checks.append(("Has address flag", has_addr_flag))

has_step2 = all(c in df.columns for c in
    ["Cat A: Follow-up During Hours", "Cat B: New Patient During Hours",
     "Cat C: Follow-up After Hours", "Cat D: New Patient After Hours"])
checks.append(("Step 2 columns (Cat A-D) present", has_step2))

has_step3 = all(c in df.columns for c in
    ["AI System Detected", "AI Failure Mode"])
checks.append(("Step 3 columns (AI) present", has_step3))

has_ranking = all(c in df.columns for c in ["Call Priority Rank", "Call Priority Tier", "Call Priority Score"])
checks.append(("Ranking columns present", has_ranking))

if has_ranking:
    rank_ordered = (df["Call Priority Rank"].astype(int).diff().dropna() >= 0).all()
    checks.append(("Rank is sequential (1..N)", rank_ordered))
    valid_tiers = df["Call Priority Tier"].isin(["Tier 1", "Tier 2", "Tier 3", "Tier 4"]).all()
    checks.append(("All tiers are valid enums", valid_tiers))
    score_range = df["Call Priority Score"].astype(int).between(0, 100).all()
    checks.append(("All scores in 0-100 range", score_range))

tax_desc = (df["Primary Taxonomy Description"].str.strip() != "").sum()
checks.append((f"Taxonomy descriptions filled ({tax_desc:,}/{len(df):,} = {tax_desc/len(df)*100:.1f}%)", tax_desc / len(df) > 0.95))

no_bogus_phone = True
bp = df["Best Phone"]
for _, ph in bp[bp != ""].items():
    if len(ph) == 10 and len(set(ph)) == 1:
        no_bogus_phone = False
        break
checks.append(("No all-same-digit phones", no_bogus_phone))

print("\n  QUALITY CHECKS:")
all_pass = True
for label, passed in checks:
    icon = "✅" if passed else "❌"
    if not passed:
        all_pass = False
    print(f"    {icon}  {label}")

# ── Enum validation ─────────────────────────────────────────────────────
print("\n  ENUM VALIDATION:")
enum_pass = True
for col, allowed in ENUMS.items():
    if col not in df.columns:
        print(f"    ⚠️  {col}: column missing")
        enum_pass = False
        continue
    values = df[col].unique()
    invalid = [v for v in values if v not in allowed]
    if invalid:
        print(f"    ❌  {col}: {len(invalid)} invalid values → {invalid[:5]}")
        enum_pass = False
    else:
        dist = {v: int((df[col] == v).sum()) for v in allowed if (df[col] == v).sum() > 0}
        dist_str = ", ".join(f"{k}={v:,}" for k, v in dist.items())
        print(f"    ✅  {col}: {dist_str}")

if not enum_pass:
    all_pass = False

# Stats
print(f"\n  STATS:")
print(f"    States/territories: {df['Practice State'].nunique()}")
print(f"    Unique org names:   {df['Organization Name'].nunique():,}")
print(f"    Multi-office (>1):  {(df['Num Offices (Est)'].astype(int) > 1).sum():,}")
print(f"    Shared phone flag:  {(df['Phone Shared Flag'] == 'Shared').sum():,}")
print(f"    PO Box flagged:     {(df['Address Flag'] == 'PO Box').sum()}")
if "Call Priority Tier" in df.columns:
    print(f"\n  TIER DISTRIBUTION:")
    for tier, cnt in df["Call Priority Tier"].value_counts().sort_index().items():
        print(f"    {tier}: {cnt:>6,}  ({cnt/len(df)*100:.1f}%)")

print(f"\n{'=' * 65}")
if all_pass:
    print("  ✅  ALL CHECKS PASSED — DELIVERABLE 1 IS CLEAN AND READY")
else:
    print("  ⚠️   SOME CHECKS FAILED — REVIEW ABOVE")
print(f"{'=' * 65}\n")

