#!/usr/bin/env python3
"""Deep data quality audit of the final deliverable CSV."""
import pandas as pd
 from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
df = pd.read_csv(CSV, dtype=str).fillna("")

print("=" * 70)
print("  DEEP DATA QUALITY AUDIT")
print("=" * 70)

# 1. Organization names — ALL CAPS? weird chars? duplicates?
print("\n── 1. ORGANIZATION NAME ISSUES ──")
names = df["Organization Name"]
all_upper = (names == names.str.upper()).sum()
print(f"  ALL-CAPS names: {all_upper:,} / {len(df):,} ({all_upper/len(df)*100:.1f}%)")
has_llc_inc = names.str.contains(r'\b(LLC|INC|PC|PLLC|LLP|PA|CORP|P\.?A\.?|P\.?C\.?)\b', case=False, regex=True).sum()
print(f"  With legal suffixes (LLC/INC/PC etc): {has_llc_inc:,}")
# Check for '<UNAVAIL>' or other placeholder values
unavail = names.str.contains(r'UNAVAIL|N/A|UNKNOWN|TEST|SAMPLE', case=False).sum()
print(f"  Suspicious placeholders (UNAVAIL/N/A/TEST): {unavail}")
# Exact name duplicates
exact_dupes = names.duplicated(keep=False).sum()
print(f"  Exact duplicate names (different NPIs): {exact_dupes:,}")
print(f"  Sample ALL-CAPS names:")
for n in names.head(5):
    print(f"    '{n}'")

# 2. DBA Name issues
print("\n── 2. DBA NAME ISSUES ──")
dba = df["DBA Name"]
has_dba = (dba.str.strip() != "").sum()
unavail_dba = dba.str.contains(r'UNAVAIL|<', case=False, na=False).sum()
print(f"  Has DBA: {has_dba:,}")
print(f"  DBA = '<UNAVAIL>' or similar: {unavail_dba}")
if unavail_dba > 0:
    print(f"  Sample bad DBA values:")
    bad_dba = dba[dba.str.contains(r'UNAVAIL|<', case=False, na=False)]
    for v in bad_dba.unique()[:5]:
        print(f"    '{v}'")

# 3. Phone number quality
print("\n── 3. PHONE NUMBER QUALITY ──")
phone = df["Practice Phone"]
best = df["Best Phone"]
print(f"  Practice Phone filled: {(phone != '').sum():,}")
print(f"  Best Phone filled:     {(best != '').sum():,}")
# Check for known bad patterns
all_same_digit = best[best != ""].str.match(r'^(\d)\1{9}$').sum()
print(f"  All-same-digit phones (e.g. 0000000000): {all_same_digit}")
starts_0 = best[best != ""].str.startswith("0").sum()
print(f"  Starts with 0: {starts_0}")
starts_1 = best[best != ""].str.startswith("1").sum()
print(f"  Starts with 1: {starts_1}")
# Duplicate phones (same phone on many NPIs = likely a billing/HQ number)
phone_counts = best[best != ""].value_counts()
mega_dupes = phone_counts[phone_counts >= 20]
print(f"  Phone numbers shared by ≥20 practices: {len(mega_dupes)}")
if len(mega_dupes) > 0:
    print(f"  Top overused phone numbers:")
    for ph, cnt in mega_dupes.head(10).items():
        orgs = df[df["Best Phone"] == ph]["Organization Name"].unique()[:3]
        print(f"    {ph} → {cnt} practices  (e.g. {', '.join(orgs[:2])})")

# 4. Address quality
print("\n── 4. ADDRESS QUALITY ──")
addr = df["Practice Address Line 1"]
po_box = addr.str.contains(r'P\.?O\.?\s*BOX|POST\s*OFFICE', case=False, regex=True).sum()
print(f"  PO Box as practice address: {po_box}")
short_addr = (addr.str.len() < 5).sum()
print(f"  Very short addresses (<5 chars): {short_addr}")

# 5. ZIP code quality
print("\n── 5. ZIP CODE QUALITY ──")
z = df["Practice ZIP"]
len_check = z.str.len().value_counts().sort_index()
print(f"  ZIP length distribution:")
for length, cnt in len_check.items():
    print(f"    {length} digits: {cnt:,}")
zip_00000 = (z == "00000").sum()
print(f"  ZIP = 00000: {zip_00000}")

# 6. State distribution sanity check
print("\n── 6. STATE SANITY CHECK ──")
non_us = df["Practice State"].isin(["GU", "PR", "VI", "AS", "MP"]).sum()
print(f"  US territories (GU/PR/VI): {non_us}")
empty_state = (df["Practice State"].str.strip() == "").sum()
print(f"  Empty state: {empty_state}")

# 7. Taxonomy / specialty issues
print("\n── 7. TAXONOMY ISSUES ──")
ptax = df["Primary Taxonomy Code"]
is_ortho_primary = ptax.isin([
    "207X00000X","207XS0114X","207XS0106X","207XS0117X",
    "207XX0004X","207XX0801X","207XP3100X","207XX0005X","207XX0900X"
])
non_ortho_primary = (~is_ortho_primary).sum()
print(f"  Primary taxonomy is NOT ortho: {non_ortho_primary:,}")
if non_ortho_primary > 0:
    non_ortho_codes = ptax[~is_ortho_primary].value_counts().head(15)
    print(f"  Top non-ortho primary taxonomy codes:")
    for code, cnt in non_ortho_codes.items():
        print(f"    {code}: {cnt:,}")

# 8. Deactivation leaks
print("\n── 8. DEACTIVATION CHECK ──")
# The NPI Deactivation Date column was filtered out in processing,
# so it shouldn't be in the output. Let's just confirm.
if "NPI Deactivation Date" in df.columns:
    deact = (df["NPI Deactivation Date"].str.strip() != "").sum()
    print(f"  ⚠️ Deactivated NPIs leaked through: {deact}")
else:
    print(f"  ✅ No deactivation column in output (filtered during processing)")

# 9. Enumeration date check
print("\n── 9. ENUMERATION DATE CHECK ──")
edate = df["Enumeration Date"]
empty_edate = (edate.str.strip() == "").sum()
print(f"  Empty enumeration date: {empty_edate}")

# 10. Step 2/3 placeholder columns
print("\n── 10. STEP 2/3 COLUMNS CHECK ──")
step_cols = [c for c in df.columns if c.startswith("Cat ") or c.startswith("AI ") or c in ["Call Status","Call Date","Call Time","Phone Tree Depth","Phone Tree Notes","Scheduling System Type","Scheduling Notes"]]
print(f"  Step 2/3 columns found: {len(step_cols)}")
for c in step_cols:
    print(f"    • {c}")

print("\n" + "=" * 70)
print("  SUMMARY OF ISSUES TO FIX")
print("=" * 70)

