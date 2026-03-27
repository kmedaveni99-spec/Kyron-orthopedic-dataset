#!/usr/bin/env python3
"""
===============================================================================
NPPES Orthopedic Surgery Practices Dataset Generator — Deliverable 1
===============================================================================
Vectorized version — processes the full 10 GB / 9.4M-row NPPES file in ~5 min.

FILTERS:
    1. Entity Type Code = '2'  (organizations only)
    2. At least one taxonomy slot (1-15) matches an ortho surgery code
    3. NPI is not deactivated
    4. Practice is in the US

OUTPUT:  orthopedic_practices_deliverable1.csv
===============================================================================
"""

import sys
import time
import pandas as pd
from pathlib import Path

# ── paths ────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
NPPES_CSV = (
    PROJECT_ROOT
    / "data" / "raw" / "monthly"
    / "NPPES_Data_Dissemination_March_2026_V2"
    / "npidata_pfile_20050523-20260308.csv"
)
OUTPUT_CSV = PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv"

CHUNK_SIZE = 250_000  # bigger chunks = fewer iterations = faster

# ── ortho taxonomy codes (NUCC 2026) ────────────────────────────────────────
ORTHO_TAXONOMY_CODES = frozenset({
    "207X00000X",   # Orthopaedic Surgery
    "207XS0114X",   # Adult Reconstructive Orthopaedic Surgery
    "207XS0106X",   # Orthopaedic Surgery of the Spine
    "207XS0117X",   # Orthopaedic Sports Medicine
    "207XX0004X",   # Foot and Ankle Surgery
    "207XX0801X",   # Orthopaedic Trauma
    "207XP3100X",   # Pediatric Orthopaedic Surgery
    "207XX0005X",   # Hand Surgery
    "207XX0900X",   # Musculoskeletal Oncology
})

TAXONOMY_DISPLAY = {
    "207X00000X": "Orthopaedic Surgery",
    "207XS0114X": "Adult Reconstructive Orthopaedic Surgery",
    "207XS0106X": "Orthopaedic Surgery of the Spine",
    "207XS0117X": "Orthopaedic Sports Medicine",
    "207XX0004X": "Foot and Ankle Surgery",
    "207XX0801X": "Orthopaedic Trauma",
    "207XP3100X": "Pediatric Orthopaedic Surgery",
    "207XX0005X": "Hand Surgery",
    "207XX0900X": "Musculoskeletal Oncology",
}

TAXONOMY_COLS = [f"Healthcare Provider Taxonomy Code_{i}" for i in range(1, 16)]
PRIMARY_SWITCH_COLS = [f"Healthcare Provider Primary Taxonomy Switch_{i}" for i in range(1, 16)]

# only the columns we need — keeps memory manageable
USE_COLS = [
    "NPI",
    "Entity Type Code",
    "Provider Organization Name (Legal Business Name)",
    "Provider Other Organization Name",
    "Provider First Line Business Practice Location Address",
    "Provider Second Line Business Practice Location Address",
    "Provider Business Practice Location Address City Name",
    "Provider Business Practice Location Address State Name",
    "Provider Business Practice Location Address Postal Code",
    "Provider Business Practice Location Address Country Code (If outside U.S.)",
    "Provider Business Practice Location Address Telephone Number",
    "Provider Business Practice Location Address Fax Number",
    "Provider First Line Business Mailing Address",
    "Provider Business Mailing Address City Name",
    "Provider Business Mailing Address State Name",
    "Provider Business Mailing Address Postal Code",
    "Provider Business Mailing Address Telephone Number",
    "Provider Enumeration Date",
    "Last Update Date",
    "NPI Deactivation Date",
    "NPI Deactivation Reason Code",
    "NPI Reactivation Date",
    "Authorized Official Last Name",
    "Authorized Official First Name",
    "Authorized Official Telephone Number",
    "Is Organization Subpart",
    "Parent Organization LBN",
    "Parent Organization TIN",
] + TAXONOMY_COLS + PRIMARY_SWITCH_COLS


# ── helpers (vectorised) ────────────────────────────────────────────────────
def clean_phone_series(s: pd.Series) -> pd.Series:
    """Vectorised: keep only digits, strip leading '1' if 11 digits, blank if != 10."""
    s = s.fillna("").astype(str).str.replace(r"\D", "", regex=True)
    mask11 = (s.str.len() == 11) & s.str.startswith("1")
    s = s.where(~mask11, s.str[1:])
    s = s.where(s.str.len() == 10, "")
    return s


def clean_zip_series(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.replace(r"\D", "", regex=True).str[:5]


def _progress(chunk_num, total_rows, matched_chunks):
    if chunk_num % 5 == 0:
        n = sum(len(c) for c in matched_chunks)
        print(f"   ⏳ Chunk {chunk_num:>3} | {total_rows:>10,} rows | ortho matches: {n:,}")


# ── main ────────────────────────────────────────────────────────────────────
def main():
    banner = (
        "=" * 72 + "\n"
        "  NPPES Orthopedic Surgery Practices — Dataset Generator\n"
        "  Deliverable 1  (vectorised)\n"
        + "=" * 72
    )
    print(banner)

    if not NPPES_CSV.exists():
        print(f"\n❌  NPPES CSV not found at:\n   {NPPES_CSV}")
        sys.exit(1)

    print(f"\n📂 Input :  {NPPES_CSV.name}  ({NPPES_CSV.stat().st_size / 1e9:.1f} GB)")
    print(f"📄 Output:  {OUTPUT_CSV.name}")
    print(f"🔬 Ortho codes: {len(ORTHO_TAXONOMY_CODES)}  |  Chunk: {CHUNK_SIZE:,} rows\n")

    t0 = time.time()
    matched_chunks: list[pd.DataFrame] = []
    total_rows = 0
    org_rows = 0

    reader = pd.read_csv(
        NPPES_CSV,
        chunksize=CHUNK_SIZE,
        dtype=str,
        usecols=USE_COLS,
        low_memory=False,
        on_bad_lines="skip",
        encoding="utf-8",
        quoting=1,
    )

    for chunk_num, chunk in enumerate(reader, start=1):
        total_rows += len(chunk)

        # ---- FILTER 1: organisations only --------------------------------
        orgs = chunk.loc[chunk["Entity Type Code"].str.strip() == "2"]
        org_rows += len(orgs)
        if orgs.empty:
            _progress(chunk_num, total_rows, matched_chunks)
            continue

        # ---- FILTER 2: not deactivated -----------------------------------
        deact = orgs["NPI Deactivation Date"].fillna("").str.strip()
        orgs = orgs.loc[deact == ""]
        if orgs.empty:
            _progress(chunk_num, total_rows, matched_chunks)
            continue

        # ---- FILTER 3: US-based ------------------------------------------
        cc = orgs[
            "Provider Business Practice Location Address Country Code (If outside U.S.)"
        ].fillna("").str.strip().str.upper()
        orgs = orgs.loc[(cc == "") | (cc == "US")]
        if orgs.empty:
            _progress(chunk_num, total_rows, matched_chunks)
            continue

        # ---- FILTER 4: has ortho taxonomy (VECTORISED — no apply!) -------
        has_ortho = pd.Series(False, index=orgs.index)
        for col in TAXONOMY_COLS:
            has_ortho = has_ortho | orgs[col].fillna("").str.strip().isin(ORTHO_TAXONOMY_CODES)

        ortho = orgs.loc[has_ortho]
        if not ortho.empty:
            matched_chunks.append(ortho.copy())

        _progress(chunk_num, total_rows, matched_chunks)

    elapsed_scan = time.time() - t0
    print(f"\n✅ Scan complete in {elapsed_scan:.1f}s")
    print(f"   Total rows scanned:      {total_rows:>10,}")
    print(f"   Organisation rows:       {org_rows:>10,}")

    if not matched_chunks:
        print("\n❌ No orthopedic practices found. Check taxonomy codes.")
        sys.exit(1)

    # ── combine & deduplicate ────────────────────────────────────────────
    df = pd.concat(matched_chunks, ignore_index=True)
    before = len(df)
    df.drop_duplicates(subset=["NPI"], keep="first", inplace=True)
    print(f"   Matched (raw):           {before:>10,}")
    print(f"   After NPI dedup:         {len(df):>10,}")

    # ── enrich (all vectorised) ──────────────────────────────────────────
    print("\n🔧 Enriching …")

    # matched ortho taxonomies as comma-separated string
    parts = []
    for col in TAXONOMY_COLS:
        s = df[col].fillna("").str.strip()
        parts.append(s.where(s.isin(ORTHO_TAXONOMY_CODES), ""))
    tax_df = pd.concat(parts, axis=1)
    df["Matched Ortho Taxonomy Codes"] = tax_df.apply(
        lambda r: ", ".join(v for v in r if v), axis=1
    )

    # primary taxonomy code
    df["Primary Taxonomy Code"] = ""
    for i in range(1, 16):
        tc = f"Healthcare Provider Taxonomy Code_{i}"
        sw = f"Healthcare Provider Primary Taxonomy Switch_{i}"
        is_primary = df[sw].fillna("").str.strip().str.upper() == "Y"
        has_code = df[tc].fillna("").str.strip() != ""
        mask = is_primary & has_code & (df["Primary Taxonomy Code"] == "")
        df.loc[mask, "Primary Taxonomy Code"] = df.loc[mask, tc].str.strip()
    # fallback: first non-empty taxonomy
    still_empty = df["Primary Taxonomy Code"] == ""
    for col in TAXONOMY_COLS:
        has_val = df[col].fillna("").str.strip() != ""
        fill_mask = still_empty & has_val
        df.loc[fill_mask, "Primary Taxonomy Code"] = df.loc[fill_mask, col].str.strip()
        still_empty = df["Primary Taxonomy Code"] == ""

    df["Primary Taxonomy Description"] = df["Primary Taxonomy Code"].map(TAXONOMY_DISPLAY).fillna("")

    # phones
    df["Practice Phone (Clean)"] = clean_phone_series(
        df["Provider Business Practice Location Address Telephone Number"]
    )
    df["Mailing Phone (Clean)"] = clean_phone_series(
        df["Provider Business Mailing Address Telephone Number"]
    )
    df["Auth Official Phone (Clean)"] = clean_phone_series(
        df["Authorized Official Telephone Number"]
    )
    best = df["Practice Phone (Clean)"].copy()
    best = best.where(best != "", df["Mailing Phone (Clean)"])
    best = best.where(best != "", df["Auth Official Phone (Clean)"])
    df["Best Phone"] = best

    df["Practice ZIP5"] = clean_zip_series(
        df["Provider Business Practice Location Address Postal Code"]
    )

    # ── select & rename ──────────────────────────────────────────────────
    out = df[[
        "NPI",
        "Provider Organization Name (Legal Business Name)",
        "Provider Other Organization Name",
        "Provider First Line Business Practice Location Address",
        "Provider Second Line Business Practice Location Address",
        "Provider Business Practice Location Address City Name",
        "Provider Business Practice Location Address State Name",
        "Practice ZIP5",
        "Provider Business Practice Location Address Telephone Number",
        "Practice Phone (Clean)",
        "Provider Business Practice Location Address Fax Number",
        "Provider First Line Business Mailing Address",
        "Provider Business Mailing Address City Name",
        "Provider Business Mailing Address State Name",
        "Provider Business Mailing Address Postal Code",
        "Mailing Phone (Clean)",
        "Best Phone",
        "Primary Taxonomy Code",
        "Primary Taxonomy Description",
        "Matched Ortho Taxonomy Codes",
        "Authorized Official Last Name",
        "Authorized Official First Name",
        "Auth Official Phone (Clean)",
        "Provider Enumeration Date",
        "Last Update Date",
        "Is Organization Subpart",
        "Parent Organization LBN",
    ]].rename(columns={
        "Provider Organization Name (Legal Business Name)": "Organization Name",
        "Provider Other Organization Name": "DBA Name",
        "Provider First Line Business Practice Location Address": "Practice Address Line 1",
        "Provider Second Line Business Practice Location Address": "Practice Address Line 2",
        "Provider Business Practice Location Address City Name": "Practice City",
        "Provider Business Practice Location Address State Name": "Practice State",
        "Practice ZIP5": "Practice ZIP",
        "Provider Business Practice Location Address Telephone Number": "Practice Phone (Raw)",
        "Practice Phone (Clean)": "Practice Phone",
        "Provider Business Practice Location Address Fax Number": "Practice Fax",
        "Provider First Line Business Mailing Address": "Mailing Address Line 1",
        "Provider Business Mailing Address City Name": "Mailing City",
        "Provider Business Mailing Address State Name": "Mailing State",
        "Provider Business Mailing Address Postal Code": "Mailing ZIP",
        "Mailing Phone (Clean)": "Mailing Phone",
        "Authorized Official Last Name": "Auth Official Last Name",
        "Authorized Official First Name": "Auth Official First Name",
        "Auth Official Phone (Clean)": "Auth Official Phone",
        "Provider Enumeration Date": "Enumeration Date",
    })

    out = out.sort_values(
        ["Practice State", "Practice City", "Organization Name"],
        na_position="last",
    ).reset_index(drop=True)

    # ── write ────────────────────────────────────────────────────────────
    out.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    elapsed = time.time() - t0

    # ── summary ──────────────────────────────────────────────────────────
    has_phone = (out["Best Phone"] != "").sum()
    print(f"\n{'=' * 72}")
    print(f"  ✅  DELIVERABLE 1 COMPLETE")
    print(f"{'=' * 72}")
    print(f"  File:             {OUTPUT_CSV.name}")
    print(f"  Total practices:  {len(out):,}")
    print(f"  Unique NPIs:      {out['NPI'].nunique():,}")
    print(f"  States covered:   {out['Practice State'].nunique()}")
    print(f"  Has phone:        {has_phone:,}  ({has_phone / len(out) * 100:.1f}%)")
    print(f"  Runtime:          {elapsed:.1f}s\n")

    print("📊 Top 10 States:")
    for st, cnt in out["Practice State"].value_counts().head(10).items():
        print(f"   {st:>5}  {cnt:>5,}")

    print("\n📊 Taxonomy Breakdown:")
    all_tax = out["Matched Ortho Taxonomy Codes"].str.split(", ").explode()
    for code, cnt in all_tax.value_counts().items():
        print(f"   {code}  {TAXONOMY_DISPLAY.get(code, code):<45}  {cnt:>5,}")

    print("\n📊 Sample rows:")
    cols = ["NPI", "Organization Name", "Practice City", "Practice State",
            "Best Phone", "Primary Taxonomy Description"]
    print(out[cols].head(5).to_string(index=False))

    print(f"\n{'─' * 72}")
    if len(out) >= 1000:
        print(f"  ✅ QUALITY GATE PASSED: {len(out):,} practices ≥ 1,000 minimum")
    else:
        print(f"  ⚠️  WARNING: {len(out):,} practices (target ≥ 1,000)")
    print(f"{'─' * 72}\n")


if __name__ == "__main__":
    main()

