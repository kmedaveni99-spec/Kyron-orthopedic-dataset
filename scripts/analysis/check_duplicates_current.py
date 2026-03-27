#!/usr/bin/env python3
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parent.parent.parent
csv = root / 'data' / 'output' / 'orthopedic_practices_deliverable1.csv'
df = pd.read_csv(csv, dtype=str).fillna('')

print('rows:', len(df))
print('npi duplicates:', int(df.duplicated(subset=['NPI']).sum()))

checks = [
    ('org_state_phone', ['Organization Name', 'Practice State', 'Best Phone']),
    ('org_addr', ['Organization Name', 'Practice Address Line 1', 'Practice City', 'Practice State']),
    ('phone_addr', ['Best Phone', 'Practice Address Line 1', 'Practice City', 'Practice State']),
    ('org_only', ['Organization Name']),
]

for name, cols in checks:
    dup_rows = int(df.duplicated(subset=cols, keep=False).sum())
    unique_rows = int(df.drop_duplicates(subset=cols).shape[0])
    print(f'{name}: dup_rows={dup_rows:,} unique_rows={unique_rows:,}')

print('\nTop duplicate groups by Organization + State + Best Phone:')
g = (
    df.groupby(['Organization Name', 'Practice State', 'Best Phone'], dropna=False)
      .size()
      .reset_index(name='count')
)
g = g[g['count'] > 1].sort_values(['count', 'Organization Name'], ascending=[False, True]).head(25)
if g.empty:
    print('None')
else:
    print(g.to_string(index=False))

print('\nSample duplicate rows by Organization + Address + City + State:')
mask = df.duplicated(
    subset=['Organization Name', 'Practice Address Line 1', 'Practice City', 'Practice State'],
    keep=False,
)
sample = df.loc[mask, [
    'Organization Name', 'NPI', 'Main Phone', 'Practice Address Line 1', 'Practice City', 'Practice State',
    'Call Priority Rank', 'Primary Taxonomy Description'
]].head(20)
if sample.empty:
    print('None')
else:
    print(sample.to_string(index=False))

