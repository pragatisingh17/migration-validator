# Migration sign-off

- Sign-off: **PASS**
- Source: `data\source_customers.csv`
- Started: 2026-12-11T16:58:39+00:00
- Finished: 2026-12-11T16:58:39+00:00
- Source rows: 15
- Successful: 8
- Failed: 6
- Skipped: 1
- Destination rows: 8

## Checks

- no_duplicate_ids: pass
- no_missing_required_fields: pass
- field_values_consistent: pass
- every_source_row_accounted: pass

## Failed records

- line 11 `C-1009`: missing_full_name
- line 12 `C-1010`: missing_email
- line 13 `C-1011`: invalid_plan
- line 14 `C-1012`: invalid_account_status
- line 15 `(blank)`: missing_customer_id
- line 16 `C-1013`: invalid_region

## Skipped records

- line 10 `C-1002`: duplicate_customer_id
