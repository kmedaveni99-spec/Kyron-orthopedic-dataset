#!/usr/bin/env python3
"""
===============================================================================
CLEANUP SCRIPT — Deliverable 1 Post-Processing
===============================================================================
Fixes all data quality issues found in the deep audit:
  1. Title-case organization names (from NPPES ALL-CAPS)
  2. Remove '<UNAVAIL>' DBA placeholder values
  3. Remove bogus phone numbers (all-same-digit, starts with 0)
  4. Flag shared phone numbers (likely HQ/billing lines)
  5. Add proper descriptions for ALL primary taxonomy codes (not just ortho)
  6. Flag PO Box practice addresses
  7. Remove placeholder/test org names
  8. Reformat phone numbers to (XXX) XXX-XXXX for readability
  9. Add a "Num Offices (est)" column using NPI-to-phone grouping
===============================================================================
"""

import pandas as pd
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC      = PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv"
OUT_CSV  = PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv"
OUT_XLSX = PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.xlsx"

df = pd.read_csv(SRC, dtype=str).fillna("")

before = len(df)
print(f"Loaded {before:,} rows, {len(df.columns)} columns\n")

# ─────────────────────────────────────────────────────────────────────
# 1. TITLE-CASE ORGANIZATION NAMES
# ─────────────────────────────────────────────────────────────────────
print("1. Fixing ALL-CAPS organization names → Title Case...")

# Words that should stay uppercase
KEEP_UPPER = {
    "LLC", "INC", "PC", "PA", "PLLC", "LLP", "MD", "DO", "DPM", "OD",
    "PT", "DDS", "DMD", "NP", "RN", "II", "III", "IV", "VI", "VII",
    "USA", "US", "SC", "PLC", "PSC", "DME", "ASC", "MRI", "CT",
    "ORS", "OBGYN", "ENT"
}

# Words that should stay lowercase in titles
KEEP_LOWER = {"of", "the", "and", "at", "in", "for", "on", "by", "to", "or", "a", "an"}

def smart_title(name: str) -> str:
    """Convert NPPES ALL-CAPS to smart title case."""
    if not name or name.strip() == "":
        return name
    words = name.strip().split()
    result = []
    for i, w in enumerate(words):
        # Strip punctuation for comparison, keep original punctuation
        clean = re.sub(r'[^A-Za-z]', '', w).upper()
        if clean in KEEP_UPPER:
            result.append(w.upper() if w == w.upper() else w)
        elif i > 0 and clean.lower() in KEEP_LOWER and len(clean) <= 3:
            result.append(w.lower())
        else:
            # Title-case but handle apostrophes and hyphens
            titled = re.sub(
                r"[A-Za-z]+('[A-Za-z]+)?",
                lambda m: m.group(0).capitalize(),
                w.lower()
            )
            result.append(titled)
    # First word always capitalized
    if result:
        w = result[0]
        clean = re.sub(r'[^A-Za-z]', '', w).upper()
        if clean not in KEEP_UPPER:
            result[0] = re.sub(
                r"[A-Za-z]+('[A-Za-z]+)?",
                lambda m: m.group(0).capitalize(),
                result[0].lower() if result[0] == result[0].lower() else result[0]
            )
    return " ".join(result)

df["Organization Name"] = df["Organization Name"].apply(smart_title)
df["DBA Name"] = df["DBA Name"].apply(smart_title)
df["Parent Organization LBN"] = df["Parent Organization LBN"].apply(smart_title)

print(f"   Sample: {df['Organization Name'].iloc[1]}")
print(f"   Sample: {df['Organization Name'].iloc[100]}")

# ─────────────────────────────────────────────────────────────────────
# 2. REMOVE '<UNAVAIL>' DBA PLACEHOLDERS
# ─────────────────────────────────────────────────────────────────────
print("\n2. Removing '<UNAVAIL>' DBA placeholders...")
unavail_mask = df["DBA Name"].str.contains(r"<UNAVAIL>|UNAVAIL", case=False, regex=True)
unavail_count = unavail_mask.sum()
df.loc[unavail_mask, "DBA Name"] = ""
print(f"   Cleared {unavail_count:,} placeholder DBA values")

# ─────────────────────────────────────────────────────────────────────
# 3. REMOVE BOGUS PHONE NUMBERS
# ─────────────────────────────────────────────────────────────────────
print("\n3. Cleaning bogus phone numbers...")

def is_valid_phone(ph: str) -> bool:
    if not ph or len(ph) != 10:
        return False
    if re.match(r'^(\d)\1{9}$', ph):     # all same digit
        return False
    if ph[0] in ('0', '1'):              # US area codes never start 0/1
        return False
    if ph[3] in ('0', '1'):              # exchange never starts 0/1
        return False
    return True

for col in ["Practice Phone", "Mailing Phone", "Best Phone", "Auth Official Phone"]:
    if col in df.columns:
        invalid = df[col].apply(lambda x: x != "" and not is_valid_phone(x)).sum()
        df.loc[df[col].apply(lambda x: x != "" and not is_valid_phone(x)), col] = ""
        print(f"   {col}: removed {invalid} invalid numbers")

# Recompute Best Phone after cleanup
df["Best Phone"] = df["Practice Phone"]
df.loc[df["Best Phone"] == "", "Best Phone"] = df["Mailing Phone"]
df.loc[df["Best Phone"] == "", "Best Phone"] = df["Auth Official Phone"]

no_phone = (df["Best Phone"] == "").sum()
print(f"   Practices with no valid phone after cleanup: {no_phone}")

# ─────────────────────────────────────────────────────────────────────
# 4. FLAG SHARED PHONE NUMBERS (billing/HQ lines)
# ─────────────────────────────────────────────────────────────────────
print("\n4. Flagging shared/HQ phone numbers...")
phone_counts = df["Best Phone"][df["Best Phone"] != ""].value_counts()
shared_phones = set(phone_counts[phone_counts >= 10].index)
df["Phone Shared Flag"] = df["Best Phone"].apply(
    lambda x: "Shared" if x in shared_phones else ""
)
flagged = (df["Phone Shared Flag"] == "Shared").sum()
print(f"   Flagged {flagged:,} practices with shared phone (≥10 NPIs)")

# ─────────────────────────────────────────────────────────────────────
# 5. ADD PROPER TAXONOMY DESCRIPTIONS FOR ALL CODES
# ─────────────────────────────────────────────────────────────────────
print("\n5. Adding descriptions for all primary taxonomy codes...")

# Extended taxonomy lookup (covers most common non-ortho codes found)
TAXONOMY_MAP = {
    # Ortho surgery
    "207X00000X": "Orthopaedic Surgery",
    "207XS0114X": "Adult Reconstructive Orthopaedic Surgery",
    "207XS0106X": "Orthopaedic Surgery of the Spine",
    "207XS0117X": "Orthopaedic Sports Medicine",
    "207XX0004X": "Foot and Ankle Surgery",
    "207XX0801X": "Orthopaedic Trauma",
    "207XP3100X": "Pediatric Orthopaedic Surgery",
    "207XX0005X": "Hand Surgery",
    "207XX0900X": "Musculoskeletal Oncology",
    # Common non-ortho primaries found in our data
    "207Q00000X": "Family Medicine",
    "207R00000X": "Internal Medicine",
    "332B00000X": "Durable Medical Equipment & Supplies",
    "208600000X": "Surgery",
    "261QM1300X": "Multi-Specialty Clinic",
    "207T00000X": "Neurological Surgery",
    "208D00000X": "General Practice",
    "174400000X": "Specialist",
    "208100000X": "Physical Medicine & Rehabilitation",
    "213E00000X": "Podiatrist",
    "208VP0014X": "Pain Medicine",
    "111N00000X": "Chiropractor",
    "207RC0000X": "Cardiovascular Disease",
    "207LP2900X": "Pediatrics — Developmental",
    "213ES0103X": "Podiatrist — Foot & Ankle Surgery",
    "207L00000X": "Anesthesiology",
    "261QA1903X": "Ambulatory Surgical Center",
    "261Q00000X": "Clinic/Center",
    "207N00000X": "Dermatology",
    "208VP0000X": "Pain Medicine",
    "207Y00000X": "Otolaryngology",
    "363L00000X": "Nurse Practitioner",
    "225100000X": "Physical Therapist",
    "282N00000X": "General Acute Care Hospital",
    "207RR0500X": "Rheumatology",
    "204C00000X": "Sports Medicine (Neuromusculoskeletal)",
    "2085R0202X": "Surgery — Reconstructive",
    "3336C0003X": "Pharmacy — Community/Retail",
    "335E00000X": "Prosthetic/Orthotic Supplier",
    "222Z00000X": "Orthotist",
    "224P00000X": "Orthotics Fitter",
    "207RI0200X": "Internal Medicine — Infectious Disease",
}

df["Primary Taxonomy Description"] = df["Primary Taxonomy Code"].map(TAXONOMY_MAP).fillna("")
filled = (df["Primary Taxonomy Description"] != "").sum()
still_empty = (df["Primary Taxonomy Description"] == "").sum()
print(f"   Described: {filled:,}  |  Still unmapped: {still_empty}")
if still_empty > 0:
    unmapped = df[df["Primary Taxonomy Description"] == ""]["Primary Taxonomy Code"].value_counts().head(10)
    print(f"   Top unmapped codes:")
    for code, cnt in unmapped.items():
        print(f"     {code}: {cnt}")

# ─────────────────────────────────────────────────────────────────────
# 6. FLAG PO BOX PRACTICE ADDRESSES
# ─────────────────────────────────────────────────────────────────────
print("\n6. Flagging PO Box practice addresses...")
po_mask = df["Practice Address Line 1"].str.contains(
    r'P\.?O\.?\s*BOX|POST\s*OFFICE', case=False, regex=True
)
df["Address Flag"] = ""
df.loc[po_mask, "Address Flag"] = "PO Box"
print(f"   Flagged {po_mask.sum()} PO Box addresses")

# ─────────────────────────────────────────────────────────────────────
# 7. REMOVE PLACEHOLDER ORG NAMES
# ─────────────────────────────────────────────────────────────────────
print("\n7. Checking for placeholder org names...")
placeholder_mask = df["Organization Name"].str.upper().str.contains(
    r'^(TEST|SAMPLE|UNAVAIL|N/A|NONE|UNKNOWN|TBD|XXXX)$', regex=True, na=False
)
if placeholder_mask.sum() > 0:
    print(f"   Removing {placeholder_mask.sum()} placeholder rows")
    df = df[~placeholder_mask].reset_index(drop=True)
else:
    print(f"   No pure placeholder org names found")

# ─────────────────────────────────────────────────────────────────────
# 8. FORMAT PHONE NUMBERS FOR READABILITY
# ─────────────────────────────────────────────────────────────────────
print("\n8. Formatting phone numbers (XXX) XXX-XXXX...")

def fmt_phone(ph: str) -> str:
    if ph and len(ph) == 10:
        return f"({ph[:3]}) {ph[3:6]}-{ph[6:]}"
    return ph

# Keep raw 10-digit in "Best Phone" for programmatic use;
# add a formatted column for readability
df["Best Phone (Formatted)"] = df["Best Phone"].apply(fmt_phone)

# ─────────────────────────────────────────────────────────────────────
# 9. ESTIMATE # OFFICES USING ORG-NAME-TO-UNIQUE-ADDRESS GROUPING
# ─────────────────────────────────────────────────────────────────────
print("\n9. Estimating number of offices per practice name...")
# Group by normalized org name, count unique addresses
norm_name = df["Organization Name"].str.upper().str.strip()
addr_key = df["Practice Address Line 1"].str.upper().str.strip() + "|" + df["Practice City"].str.upper().str.strip() + "|" + df["Practice State"].str.upper().str.strip()
office_df = pd.DataFrame({"norm_name": norm_name, "addr_key": addr_key})
office_counts = office_df.groupby("norm_name")["addr_key"].nunique()
df["Num Offices (Est)"] = norm_name.map(office_counts).fillna(1).astype(int).astype(str)
multi = (df["Num Offices (Est)"].astype(int) > 1).sum()
print(f"   Practices with >1 estimated office: {multi:,}")

# ─────────────────────────────────────────────────────────────────────
# 10. REORDER COLUMNS FOR CLEAN OUTPUT
# ─────────────────────────────────────────────────────────────────────
print("\n10. Reordering columns for final output...")

# Core identification
core_cols = [
    "NPI",
    "Organization Name",
    "DBA Name",
]
# Location
loc_cols = [
    "Practice Address Line 1",
    "Practice Address Line 2",
    "Practice City",
    "Practice State",
    "Practice ZIP",
    "Address Flag",
]
# Contact
contact_cols = [
    "Best Phone",
    "Best Phone (Formatted)",
    "Practice Phone",
    "Practice Phone (Raw)",
    "Practice Fax",
    "Mailing Phone",
    "Auth Official Phone",
    "Phone Shared Flag",
]
# Org metadata
meta_cols = [
    "Primary Taxonomy Code",
    "Primary Taxonomy Description",
    "Matched Ortho Taxonomy Codes",
    "Num Offices (Est)",
    "Is Organization Subpart",
    "Parent Organization LBN",
    "Auth Official Last Name",
    "Auth Official First Name",
    "Enumeration Date",
    "Last Update Date",
]
# Mailing
mail_cols = [
    "Mailing Address Line 1",
    "Mailing City",
    "Mailing State",
    "Mailing ZIP",
]
# Step 2/3 columns
step_cols = [c for c in df.columns if c.startswith("Cat ") or c.startswith("AI ") or
             c in ("Call Status", "Call Date", "Call Time", "Phone Tree Depth",
                    "Phone Tree Notes", "Scheduling System Type", "Scheduling Notes")]

all_ordered = core_cols + loc_cols + contact_cols + meta_cols + mail_cols + step_cols
# Add any remaining columns we missed
remaining = [c for c in df.columns if c not in all_ordered]
final_cols = all_ordered + remaining

# Only keep columns that exist
final_cols = [c for c in final_cols if c in df.columns]
df = df[final_cols]

# ─────────────────────────────────────────────────────────────────────
# SAVE
# ─────────────────────────────────────────────────────────────────────
print(f"\n{'=' * 60}")
df.to_csv(OUT_CSV, index=False, encoding="utf-8")
print(f"✅ CSV saved:   {OUT_CSV}")

df.to_excel(OUT_XLSX, index=False, engine="openpyxl")
print(f"✅ Excel saved: {OUT_XLSX}")

print(f"\n   Final rows:    {len(df):,}")
print(f"   Final columns: {len(df.columns)}")

# Quick validation
has_phone = (df["Best Phone"] != "").sum()
has_name = (df["Organization Name"].str.strip() != "").sum()
has_loc = ((df["Practice City"].str.strip() != "") & (df["Practice State"].str.strip() != "")).sum()

print(f"\n   Name filled:   {has_name:,} / {len(df):,}")
print(f"   Phone filled:  {has_phone:,} / {len(df):,}")
print(f"   Location filled: {has_loc:,} / {len(df):,}")

print(f"\n   Sample cleaned rows:")
sample_cols = ["NPI", "Organization Name", "Practice City", "Practice State",
               "Best Phone (Formatted)", "Primary Taxonomy Description", "Num Offices (Est)"]
avail = [c for c in sample_cols if c in df.columns]
print(df[avail].head(8).to_string(index=False))
print(f"{'=' * 60}")

