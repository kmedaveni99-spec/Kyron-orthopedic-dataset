#!/usr/bin/env python3
"""Quick patch: Title-case city names and fill remaining taxonomy descriptions."""
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
XLSX = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.xlsx")
df = pd.read_csv(CSV, dtype=str).fillna("")

print("Patching city names and taxonomy descriptions...\n")

# 1. Title-case city names
for col in ["Practice City", "Mailing City"]:
    if col in df.columns:
        before = df[col].iloc[0] if len(df) > 0 else ""
        df[col] = df[col].str.title()
        after = df[col].iloc[0] if len(df) > 0 else ""
        print(f"  {col}: '{before}' → '{after}'")

# 2. Title-case address lines
for col in ["Practice Address Line 1", "Practice Address Line 2", "Mailing Address Line 1"]:
    if col in df.columns:
        df[col] = df[col].str.title()

# 3. Fill remaining taxonomy descriptions via NUCC lookup
# These are the top unmapped codes from the audit
EXTRA_TAXONOMY = {
    "208000000X": "Pediatric Surgery",
    "207P00000X": "Emergency Medicine",
    "2081P2900X": "Sports Medicine",
    "207V00000X": "Obstetrics & Gynecology",
    "261QR1300X": "Rural Health Clinic",
    "207QS0010X": "Family Medicine — Sports Medicine",
    "208800000X": "Urology",
    "261QU0200X": "Urgent Care Clinic",
    "363A00000X": "Physician Assistant",
    "208M00000X": "Hospitalist",
    "207VB0002X": "Bariatric Medicine",
    "2085R0001X": "General Surgery",
    "207RG0300X": "Geriatric Medicine",
    "202D00000X": "Sports Medicine (Integrative)",
    "207W00000X": "Ophthalmology",
    "207K00000X": "Allergy & Immunology",
    "208G00000X": "Thoracic Surgery",
    "2086S0102X": "Surgery — Surgical Critical Care",
    "208C00000X": "Colon & Rectal Surgery",
    "247200000X": "Technician (Orthopaedic)",
    "246ZA2600X": "Specialist Technologist — Radiologic",
    "208VP0014X": "Pain Medicine",
    "213ES0131X": "Podiatrist — Foot Surgery",
    "367A00000X": "Advanced Practice Midwife",
    "364S00000X": "Clinical Nurse Specialist",
    "106E00000X": "Psychologist — Marriage & Family Therapist",
    "251E00000X": "Home Health Agency",
    "251G00000X": "Hospice",
    "246ZC0007X": "Specialist Technologist — Cardiovascular",
    "367500000X": "Nurse Anesthetist",
    "225X00000X": "Occupational Therapist",
    "207RE0101X": "Internal Medicine — Endocrinology",
    "207RN0300X": "Internal Medicine — Nephrology",
    "207RH0003X": "Internal Medicine — Hematology & Oncology",
    "335V00000X": "Custom Prosthetic/Orthotic",
    "332BN1400X": "DME — Nursing Facility Supplies",
    "332BP3500X": "DME — Parenteral/Enteral",
    "171000000X": "Military Health Care Provider",
    "174MM1900X": "Specialist — General Practice",
    "2084P0800X": "Psychiatry",
    "246ZB0301X": "Specialist Technologist — Bone Densitometry",
    "246ZB0500X": "Specialist Technologist — Body Section",
    "246ZB0600X": "Specialist Technologist — Breast",
    "235Z00000X": "Speech-Language Pathologist",
}

# Merge: keep existing descriptions, fill only blanks
existing = df["Primary Taxonomy Description"]
mapped = df["Primary Taxonomy Code"].map(EXTRA_TAXONOMY).fillna("")
df["Primary Taxonomy Description"] = existing.where(existing != "", mapped)

still_empty = (df["Primary Taxonomy Description"] == "").sum()
print(f"\n  Taxonomy descriptions — still unmapped: {still_empty}")
if still_empty > 0 and still_empty < 50:
    unmapped = df[df["Primary Taxonomy Description"] == ""]["Primary Taxonomy Code"].value_counts()
    for code, cnt in unmapped.head(10).items():
        print(f"    {code}: {cnt}")

# 4. Save
df.to_csv(CSV, index=False, encoding="utf-8")
df.to_excel(XLSX, index=False, engine="openpyxl")

print(f"\n✅ Patched and saved ({len(df):,} rows, {len(df.columns)} cols)")
print(f"\nSample:")
cols = ["NPI", "Organization Name", "Practice City", "Practice State",
        "Best Phone (Formatted)", "Primary Taxonomy Description", "Num Offices (Est)"]
avail = [c for c in cols if c in df.columns]
print(df[avail].head(8).to_string(index=False))
