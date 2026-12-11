import json
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.migrate import migrate, write_report
from app.models import Customer

SOURCE = Path("data/source_customers.csv")
FIXED = Path("data/source_customers_fixed.csv")


def test_rejects_invalid_rows_and_keeps_destination_consistent(tmp_path: Path):
    database = f"sqlite:///{tmp_path / 'customers.db'}"
    report = migrate(SOURCE, database, reset=True)

    assert report.source_count == 15
    assert report.successful == 8
    assert report.failed == 6
    assert report.skipped == 1
    assert report.destination_count == 8
    assert report.sign_off == "PASS"
    assert report.checks["no_duplicate_ids"]
    assert report.checks["field_values_consistent"]

    failed = {row.customer_id: row.reasons for row in report.outcomes if row.status == "failed"}
    assert "missing_full_name" in failed["C-1009"]
    assert "missing_email" in failed["C-1010"]
    assert "invalid_plan" in failed["C-1011"]
    assert "invalid_account_status" in failed["C-1012"]
    assert "missing_customer_id" in failed[""]
    assert "invalid_region" in failed["C-1013"]
    skipped = [row for row in report.outcomes if row.status == "skipped"]
    assert skipped[0].customer_id == "C-1002"
    assert skipped[0].reasons == ["duplicate_customer_id"]

    engine = create_engine(database)
    with Session(engine) as session:
        stored = session.scalars(select(Customer).where(Customer.customer_id == "C-1001")).one()
    assert stored.plan == "premium"
    assert stored.region == "IN"
    assert stored.account_status == "active"
    assert stored.email == "asha.rao@example.com"


def test_rerun_skips_existing_records_then_fixed_file_loads_the_rest(tmp_path: Path):
    database = f"sqlite:///{tmp_path / 'customers.db'}"
    first = migrate(SOURCE, database, reset=True)
    second = migrate(SOURCE, database, reset=False)
    assert first.successful == 8
    assert second.successful == 0
    assert second.skipped == 9
    assert second.failed == 6
    assert second.destination_count == 8

    repaired = migrate(FIXED, database, reset=False)
    assert repaired.failed == 0
    assert repaired.successful == 6
    assert repaired.skipped == 8
    assert repaired.destination_count == 14
    assert repaired.sign_off == "PASS"


def test_empty_source_accounts_for_zero_rows(tmp_path: Path):
    source = tmp_path / "empty.csv"
    source.write_text(
        "customer_id,full_name,email,plan,region,account_status,source_system\n",
        encoding="utf-8",
    )
    report = migrate(source, f"sqlite:///{tmp_path / 'empty.db'}", reset=True)
    assert report.source_count == 0
    assert report.successful == 0
    assert report.failed == 0
    assert report.skipped == 0
    assert report.sign_off == "PASS"


def test_report_files_list_failed_and_skipped_records(tmp_path: Path):
    report = migrate(SOURCE, f"sqlite:///{tmp_path / 'customers.db'}", reset=True)
    json_path, text_path = write_report(report, tmp_path / "reports")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    text = text_path.read_text(encoding="utf-8")
    assert payload["sign_off"] == "PASS"
    assert payload["failed"] == 6
    assert "C-1011" in text
    assert "duplicate_customer_id" in text


def test_destination_check_fails_when_a_bad_row_is_already_stored(tmp_path: Path):
    database = f"sqlite:///{tmp_path / 'customers.db'}"
    engine = create_engine(database)
    from app.models import Base

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(
            Customer(
                customer_id="C-1",
                full_name="Broken",
                email="not-an-email",
                plan="enterprise",
                region="USA",
                account_status="deleted",
                source_system="manual",
            )
        )
        session.commit()

    source = tmp_path / "one.csv"
    source.write_text(
        "customer_id,full_name,email,plan,region,account_status,source_system\n"
        "C-2,Valid Person,valid.person@example.com,basic,US,active,billing-v1\n",
        encoding="utf-8",
    )
    report = migrate(source, database, reset=False)
    assert report.successful == 1
    assert report.checks["field_values_consistent"] is False
    assert report.sign_off == "FAIL"
