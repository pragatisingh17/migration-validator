"""Read customer records, migrate the valid ones, and write a sign-off report."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.models import Base, Customer

PLANS = {"basic", "standard", "premium"}
STATUSES = {"active", "inactive", "suspended"}
REQUIRED = ("customer_id", "full_name", "email", "plan", "region", "account_status")


@dataclass
class RowOutcome:
    line: int
    customer_id: str
    status: str
    reasons: list[str] = field(default_factory=list)


@dataclass
class MigrationReport:
    started_at: str
    finished_at: str
    source_path: str
    destination: str
    source_count: int
    successful: int
    failed: int
    skipped: int
    destination_count: int
    checks: dict[str, bool]
    sign_off: str
    outcomes: list[RowOutcome]

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["outcomes"] = [asdict(row) for row in self.outcomes]
        return payload


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def transform(raw: dict[str, str]) -> dict[str, str]:
    values = {key: (raw.get(key) or "").strip() for key in (*REQUIRED, "source_system")}
    values["email"] = values["email"].lower()
    values["plan"] = values["plan"].lower()
    values["region"] = values["region"].upper()
    values["account_status"] = values["account_status"].lower()
    return values


def validate_row(row: dict[str, str]) -> list[str]:
    reasons: list[str] = []
    for column in REQUIRED:
        if not row[column]:
            reasons.append(f"missing_{column}")
    if row["email"] and "@" not in row["email"]:
        reasons.append("invalid_email")
    if row["plan"] and row["plan"] not in PLANS:
        reasons.append("invalid_plan")
    if row["account_status"] and row["account_status"] not in STATUSES:
        reasons.append("invalid_account_status")
    if row["region"] and len(row["region"]) != 2:
        reasons.append("invalid_region")
    return reasons


def destination_checks(session: Session) -> dict[str, bool]:
    rows = session.scalars(select(Customer)).all()
    ids = [row.customer_id for row in rows]
    consistent = all(
        row.plan in PLANS
        and row.account_status in STATUSES
        and len(row.region) == 2
        and "@" in row.email
        and row.full_name.strip()
        for row in rows
    )
    return {
        "no_duplicate_ids": len(ids) == len(set(ids)),
        "no_missing_required_fields": all(
            row.customer_id and row.full_name and row.email and row.plan and row.region and row.account_status
            for row in rows
        ),
        "field_values_consistent": consistent,
    }


def migrate(
    source: Path,
    database_url: str,
    *,
    reset: bool = False,
) -> MigrationReport:
    started = utc_now()
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    outcomes: list[RowOutcome] = []
    seen: set[str] = set()

    with Session(engine) as session:
        if reset:
            session.query(Customer).delete()
            session.commit()

        existing = set(session.scalars(select(Customer.customer_id)).all())
        for index, raw in enumerate(load_rows(source), start=2):
            row = transform(raw)
            customer_id = row["customer_id"]
            reasons = validate_row(row)
            if reasons:
                outcomes.append(RowOutcome(index, customer_id, "failed", reasons))
                continue
            if customer_id in seen or customer_id in existing:
                outcomes.append(RowOutcome(index, customer_id, "skipped", ["duplicate_customer_id"]))
                continue
            session.add(Customer(**row))
            seen.add(customer_id)
            outcomes.append(RowOutcome(index, customer_id, "successful", []))

        session.commit()
        checks = destination_checks(session)
        destination_count = session.scalar(select(func.count()).select_from(Customer)) or 0

    successful = sum(row.status == "successful" for row in outcomes)
    failed = sum(row.status == "failed" for row in outcomes)
    skipped = sum(row.status == "skipped" for row in outcomes)
    source_count = successful + failed + skipped
    accounted = source_count == len(outcomes)
    sign_off = "PASS" if accounted and all(checks.values()) else "FAIL"

    return MigrationReport(
        started_at=started,
        finished_at=utc_now(),
        source_path=str(source),
        destination=database_url,
        source_count=source_count,
        successful=successful,
        failed=failed,
        skipped=skipped,
        destination_count=int(destination_count),
        checks={**checks, "every_source_row_accounted": accounted},
        sign_off=sign_off,
        outcomes=outcomes,
    )


def write_report(report: MigrationReport, directory: Path) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "migration-report.json"
    text_path = directory / "sign-off.md"
    json_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")

    failed_rows = [row for row in report.outcomes if row.status == "failed"]
    skipped_rows = [row for row in report.outcomes if row.status == "skipped"]
    lines = [
        "# Migration sign-off",
        "",
        f"- Sign-off: **{report.sign_off}**",
        f"- Source: `{report.source_path}`",
        f"- Started: {report.started_at}",
        f"- Finished: {report.finished_at}",
        f"- Source rows: {report.source_count}",
        f"- Successful: {report.successful}",
        f"- Failed: {report.failed}",
        f"- Skipped: {report.skipped}",
        f"- Destination rows: {report.destination_count}",
        "",
        "## Checks",
        "",
    ]
    lines.extend(f"- {name}: {'pass' if ok else 'fail'}" for name, ok in report.checks.items())
    lines.extend(["", "## Failed records", ""])
    if not failed_rows:
        lines.append("None.")
    else:
        lines.extend(f"- line {row.line} `{row.customer_id or '(blank)'}`: {', '.join(row.reasons)}" for row in failed_rows)
    lines.extend(["", "## Skipped records", ""])
    if not skipped_rows:
        lines.append("None.")
    else:
        lines.extend(f"- line {row.line} `{row.customer_id}`: {', '.join(row.reasons)}" for row in skipped_rows)
    lines.append("")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, text_path


def append_log(report: MigrationReport, log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(
            f"{report.finished_at} sign_off={report.sign_off} "
            f"success={report.successful} failed={report.failed} skipped={report.skipped} "
            f"destination={report.destination_count}\n"
        )
        for row in report.outcomes:
            if row.status != "successful":
                handle.write(
                    f"{report.finished_at} {row.status.upper()} line={row.line} "
                    f"id={row.customer_id or '(blank)'} reasons={','.join(row.reasons)}\n"
                )


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate and validate customer records")
    parser.add_argument("--source", type=Path, default=Path("data/source_customers.csv"))
    parser.add_argument("--database-url", default="sqlite:///data/destination.db")
    parser.add_argument("--report-dir", type=Path, default=Path("reports/sample"))
    parser.add_argument("--log", type=Path, default=Path("logs/migration.log"))
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    report = migrate(args.source, args.database_url, reset=args.reset)
    json_path, text_path = write_report(report, args.report_dir)
    append_log(report, args.log)
    print(f"sign_off={report.sign_off} success={report.successful} failed={report.failed} skipped={report.skipped}")
    print(f"report={json_path}")
    print(f"sign_off_file={text_path}")


if __name__ == "__main__":
    main()
