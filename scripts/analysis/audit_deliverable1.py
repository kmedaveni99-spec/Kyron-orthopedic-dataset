#!/usr/bin/env python3
"""Audit the Deliverable 1 CSV against all requirements."""
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
df = pd.read_csv(CSV, dtype=str)

print("=" * 60)
print("  DELIVERABLE 1 — AUDIT REPORT")
print("=" * 60)

print(f"\nRows: {len(df):,}   Columns: {len(df.columns)}")
print("\nColumns:")
for c in df.columns:
    print(f"  • {c}")

print("\n--- KEY FIELD COMPLETENESS ---")
key_cols = [
    "NPI", "Organization Name", "Practice Address Line 1",
    "Practice City", "Practice State", "Practice ZIP",
    "Best Phone", "Primary Taxonomy Code", "Matched Ortho Taxonomy Codes",
]
for c in key_cols:
    empty = df[c].isna().sum() + (df[c].fillna("").str.strip() == "").sum()
    pct = (len(df) - empty) / len(df) * 100
    print(f"  {c:<35} filled: {len(df)-empty:>6} / {len(df):>6}  ({pct:.1f}%)")

print("\n--- GEOGRAPHIC COVERAGE ---")
states = sorted(df["Practice State"].dropna().unique())
print(f"States/territories: {len(states)}")
print(f"  {', '.join(states)}")

print("\n--- PHONE COVERAGE ---")
has_phone = (df["Best Phone"].fillna("").str.strip() != "").sum()
print(f"Practices with phone: {has_phone:,} / {len(df):,}  ({has_phone/len(df)*100:.1f}%)")

has_practice_phone = (df["Practice Phone"].fillna("").str.strip() != "").sum()
print(f"Practices with direct practice phone: {has_practice_phone:,}")

print("\n--- TOP 10 STATES ---")
for st, cnt in df["Practice State"].value_counts().head(10).items():
    print(f"  {st:>5}  {cnt:>5,}")

print("\n--- TAXONOMY BREAKDOWN ---")
all_tax = df["Matched Ortho Taxonomy Codes"].str.split(", ").explode()
for code, cnt in all_tax.value_counts().items():
    print(f"  {code}  {cnt:>5,}")

print("\n--- SUBPART ORGS ---")
sub = df[df["Is Organization Subpart"] == "Y"]
print(f"Subparts: {len(sub):,} / {len(df):,}")
has_parent = (sub["Parent Organization LBN"].fillna("").str.strip() != "").sum()
print(f"With parent org name: {has_parent:,}")


print("\n--- SAMPLE ROWS ---")
sample_cols = ["NPI", "Organization Name", "Practice City", "Practice State", "Best Phone"]
print(df[sample_cols].head(8).to_string(index=False))

print("\n" + "=" * 60)
req_met = len(df) >= 1000
print(f"  MINIMUM 1,000 ROWS:  {'✅ PASSED' if req_met else '❌ FAILED'}  ({len(df):,})")
has_name = (df["Organization Name"].fillna("").str.strip() != "").sum() == len(df)
print(f"  EVERY ROW HAS NAME:  {'✅ PASSED' if has_name else '❌ FAILED'}")
has_loc = ((df["Practice City"].fillna("").str.strip() != "") & (df["Practice State"].fillna("").str.strip() != "")).sum()
print(f"  EVERY ROW HAS LOC:   {'✅ PASSED' if has_loc == len(df) else '⚠️  ' + str(has_loc) + '/' + str(len(df))}")
phone_ok = has_phone / len(df) >= 0.95
print(f"  PHONE ≥95%:          {'✅ PASSED' if phone_ok else '❌ FAILED'}  ({has_phone/len(df)*100:.1f}%)")
print("=" * 60)
