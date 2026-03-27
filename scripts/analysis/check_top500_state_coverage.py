#!/usr/bin/env python3
from pathlib import Path
import pandas as pd

path = Path(__file__).resolve().parent.parent.parent / 'data' / 'output' / 'orthopedic_practices_deliverable1_top5000.csv'
df = pd.read_csv(path, dtype=str).fillna('')

states_50 = {
    'AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA','ME','MD',
    'MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC',
    'SD','TN','TX','UT','VT','VA','WA','WV','WI','WY'
}

first_500 = df.head(500)
first_500_codes = set(first_500['Practice State'].astype(str).str.strip())
all_codes = set(df['Practice State'].astype(str).str.strip())

first_500_us_states = sorted(states_50 & first_500_codes)
missing_us_states = sorted(states_50 - first_500_codes)
first_500_non_state_codes = sorted(first_500_codes - states_50)
all_non_state_codes = sorted(all_codes - states_50)

print(f'First 500 rows: {len(first_500):,}')
print(f'Distinct state/territory/DC codes in first 500: {len(first_500_codes)}')
print(f'US states represented in first 500: {len(first_500_us_states)} / 50')
print(f'Missing US states from first 500: {missing_us_states}')
print(f'Non-state codes in first 500: {first_500_non_state_codes}')
print()
print(f"Top 5000 rows distinct state/territory/DC codes: {df['Practice State'].nunique()}")
print(f'US states represented in top 5000: {len(states_50 & all_codes)} / 50')
print(f'Non-state codes in top 5000: {all_non_state_codes}')

