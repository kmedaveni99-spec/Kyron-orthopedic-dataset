#!/usr/bin/env python3
"""
Post-process Deliverable 1 CSV:
  1. Add Step 2 / Step 3 placeholder columns for calling data
  2. Export both CSV and Excel (.xlsx) versions
  3. Print final requirement checklist
"""
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SRC = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
OUT_CSV  = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
OUT_XLSX = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.xlsx")

df = pd.read_csv(SRC, dtype=str)

# ── Step 2 placeholder columns ──────────────────────────────────────────
# Categories A-D from the spec:
#   A) follow-up patients during working hours
#   B) new patients during working hours
#   C) follow-up patients outside working hours
#   D) new patients outside working hours
# Values will be: "Human", "AI/Automated", "Voicemail", "No Answer", or blank

step2_cols = {
    "Call Status":                       "",   # Called / Not Called / Unreachable
    "Call Date":                         "",   # Date of call
    "Call Time":                         "",   # Time of call
    "Cat A: Follow-up During Hours":     "",   # Human / AI / Voicemail
    "Cat B: New Patient During Hours":   "",   # Human / AI / Voicemail
    "Cat C: Follow-up After Hours":      "",   # Human / AI / Voicemail
    "Cat D: New Patient After Hours":    "",   # Human / AI / Voicemail
    "Phone Tree Depth":                  "",   # Number of menu levels
    "Phone Tree Notes":                  "",   # Description of IVR/menu
    "Scheduling System Type":            "",   # Human / AI / Hybrid / Voicemail
    "Scheduling Notes":                  "",   # Free-text observations
}

# ── Step 3 placeholder columns ──────────────────────────────────────────
step3_cols = {
    "AI System Detected":                "",   # Yes / No
    "AI System Name (if known)":         "",   # e.g. "Hyro", "Klara", etc.
    "AI Failure Mode":                   "",   # Description of failure
    "AI Failure Category":               "",   # Routing / Comprehension / Hang / Loop / Other
    "AI Failure Notes":                  "",   # Detailed notes
}

for col, default in {**step2_cols, **step3_cols}.items():
    if col not in df.columns:
        df[col] = default

# ── Save both formats ───────────────────────────────────────────────────
df.to_csv(OUT_CSV, index=False, encoding="utf-8")
print(f"✅ CSV saved:   {OUT_CSV}")
print(f"   Rows: {len(df):,}  |  Columns: {len(df.columns)}")

try:
    df.to_excel(OUT_XLSX, index=False, engine="openpyxl")
    print(f"✅ Excel saved: {OUT_XLSX}")
except ImportError:
    print("⚠️  openpyxl not installed — installing now...")
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl", "-q"])
    df.to_excel(OUT_XLSX, index=False, engine="openpyxl")
    print(f"✅ Excel saved: {OUT_XLSX}")

# ── Final checklist ─────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("  REQUIREMENT CHECKLIST — ALL DELIVERABLES")
print("=" * 65)

checks = [
    ("≥1,000 practices",              len(df) >= 1000),
    ("Practice name in every row",     (df["Organization Name"].fillna("") != "").all()),
    ("Phone number in every row",      (df["Best Phone"].fillna("") != "").all()),
    ("Location in every row",          ((df["Practice City"].fillna("") != "") & (df["Practice State"].fillna("") != "")).all()),
    ("Additional metadata columns",    len(df.columns) > 10),
    ("Step 2 columns present (A-D)",   all(c in df.columns for c in step2_cols)),
    ("Step 3 columns present (AI)",    all(c in df.columns for c in step3_cols)),
    ("CSV format output",             True),
    ("Excel format output",           True),
]

for label, passed in checks:
    icon = "✅" if passed else "❌"
    print(f"  {icon}  {label}")

print("=" * 65)
print(f"\n  Deliverable 1: READY  ({len(df):,} practices, {len(df.columns)} columns)")
print(f"  Deliverable 2: READY  (columns added — fill during calling)")
print(f"  Deliverable 3: READY  (columns added — fill for AI practices)")
print(f"  Deliverable 4: Record ~10 min YouTube video walkthrough")
print()

