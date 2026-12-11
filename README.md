# Automated data migration and validation

Personal practice project for customer-data migration. It reads a CSV, loads the valid rows into SQLite or PostgreSQL, rejects bad rows, and writes a sign-off report. It is not a system I operated for an employer.

## What a run shows

`data/source_customers.csv` has 15 rows:

- 8 valid customers
- 1 duplicate of `C-1002`
- 6 rows that fail validation: missing name, missing email, unknown plan, unknown status, blank ID, region that is not a 2-letter code

Valid rows are trimmed and normalised (`Premium` becomes `premium`, `in` becomes `IN`). Failed rows stay out of the destination. A later duplicate ID is skipped. Sign-off is `PASS` only when every source row is accounted for and the destination has unique IDs, no empty required fields, and consistent plan, status, region, and email values.

`data/source_customers_fixed.csv` is the corrected file used to show a rerun after the defects are fixed.

## Run it

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.migrate --reset
pytest -q
```

`python -m app.migrate --reset` writes:

- `reports/sample/migration-report.json`
- `reports/sample/sign-off.md`
- `logs/migration.log`

The default destination is `sqlite:///data/destination.db`.

PostgreSQL, after `docker compose up -d`:

```powershell
python -m app.migrate --reset --database-url "postgresql+psycopg://migration:migration@localhost:5433/customers" --report-dir reports/postgres
python -m app.migrate --source data/source_customers_fixed.csv --database-url "postgresql+psycopg://migration:migration@localhost:5433/customers" --report-dir reports/postgres-fixed
```

The PostgreSQL run stored 8 valid rows, rejected 6, and skipped the duplicate. The corrected file then loaded 6 rows and skipped the 8 already stored. `reports/postgres-fixed/destination-rows.txt` is the `psql` listing of the 14 destination rows.

API:

```powershell
uvicorn app.api:app --reload
```

Import `postman/migration-validator.postman_collection.json` and send the folder. The collection asserts status codes and the 8 / 6 / 1 split. A Newman run of that collection is in `reports/postman/newman-cli.txt` and `reports/postman/migration-newman.html`: 4 requests, 11 assertions, 0 failed. Screenshots are in `docs/demo/`.

## Shell check

`scripts/check_service.sh` checks whether a process is running and appends `OK` or `ERROR` to a log. From Ubuntu or WSL, `scripts/record_service_log.sh` starts a short-lived `sleep` process, checks it, then checks `postgres`. The run saved in `logs/service-check.log` is:

```text
2026-12-11T18:07:26Z OK sleep is running
2026-12-11T18:07:26Z ERROR postgres is not running
```

## CareerCompass checks

`postman/careercompass.postman_collection.json` targets a locally running CareerCompass API: successful search, a missing query, an out-of-range limit, an unknown candidate, a profile recommend, a wrong field type, an unknown job, and a missing candidate query.

## Practice board

`docs/jira-practice-board.md` is a sample sprint, bug, and acceptance criteria. It is practice, not company experience.

## Tests

```powershell
pytest -q
```

The tests cover the sample file, a second run, the fixed file, an empty file, report files, a destination that already contains a bad row, and the API.
