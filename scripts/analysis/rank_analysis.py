#!/usr/bin/env python3
"""Analyze ranking signals and check data distribution."""
import pandas as pd
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV = str(PROJECT_ROOT / "data" / "output" / "orthopedic_practices_deliverable1.csv")
df = pd.read_csv(CSV, dtype=str).fillna('')

print('=== RANKING SIGNAL ANALYSIS ===\n')

ortho_codes = {'207X00000X','207XS0114X','207XS0106X','207XS0117X',
               '207XX0004X','207XX0801X','207XP3100X','207XX0005X','207XX0900X'}

is_ortho_primary = df['Primary Taxonomy Code'].isin(ortho_codes)
print(f'Primary taxonomy IS ortho:  {is_ortho_primary.sum():,}')
print(f'Primary taxonomy NOT ortho: {(~is_ortho_primary).sum():,}')

offices = df['Num Offices (Est)'].astype(int)
print(f'\nOffices: 1={(offices==1).sum():,}  2-3={(offices.between(2,3)).sum():,}  4+={(offices>=4).sum():,}')

has_practice = (df['Practice Phone'] != '').sum()
has_best = (df['Best Phone'] != '').sum()
print(f'\nDirect practice phone: {has_practice:,}  Fallback: {has_best - has_practice}')

shared = (df['Phone Shared Flag'] == 'Shared').sum()
print(f'Shared phone: {shared:,}  Unique: {has_best - shared:,}')

sub = (df['Is Organization Subpart'] == 'Y').sum()
print(f'\nSubpart: {sub:,}  Main org: {len(df)-sub:,}')

def parse_date(d):
    for fmt in ('%m/%d/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(d, fmt)
        except:
            continue
    return None

dates = df['Last Update Date'].apply(parse_date)
recent = (dates >= datetime(2024, 1, 1)).sum()
older = ((dates < datetime(2024, 1, 1)) & dates.notna()).sum()
print(f'\nUpdated 2024+: {recent:,}  Before 2024: {older:,}  No date: {dates.isna().sum()}')

multi_tax = df['Matched Ortho Taxonomy Codes'].str.contains(',', na=False).sum()
print(f'\nMulti ortho taxonomy: {multi_tax:,}  Single: {len(df)-multi_tax:,}')

po = (df['Address Flag'] == 'PO Box').sum()
print(f'PO Box address: {po}')

print(f'\nDBA column non-empty: {(df["DBA Name"].str.strip() != "").sum()}')
