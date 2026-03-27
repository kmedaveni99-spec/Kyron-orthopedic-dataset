# Final 5000 Submission Note

This package is ready for Deliverable 1 submission.

## Files

- `orthopedic_practices_final5000_submission.xlsx`
- `orthopedic_practices_final5000_submission.csv`
- `orthopedic_practices_final5000_submission_simple.xlsx`
- `orthopedic_practices_final5000_submission_simple.csv`

## How this set was built

- Source: top 5000 ranked, deduped calling dataset.
- Deduped by normalized practice location:
  - Organization Name
  - Practice Address Line 1
  - Practice City
  - Practice State
- Guarantees all **50 US states** are represented.
- Remaining rows filled by best call priority rank.

## Final checks

- Rows: **5,000**
- US states represented: **50 / 50**
- Non-state codes present: **['DC', 'GU', 'PR', 'VI']**
- Every row has organization name, phone, city, and state.
