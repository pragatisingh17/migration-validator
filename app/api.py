from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.migrate import append_log, migrate, write_report
from app.models import Base, Customer

app = FastAPI(title="Migration Validator", version="0.1.0")
DEFAULT_DATABASE = "sqlite:///data/destination.db"
REPORT_DIR = Path("reports/latest")
LOG_PATH = Path("logs/migration.log")


class MigrateIn(BaseModel):
    model_config = ConfigDict(strict=True)

    source: str = "data/source_customers.csv"
    database_url: str = DEFAULT_DATABASE
    reset: bool = False


class OutcomeOut(BaseModel):
    line: int
    customer_id: str
    status: str
    reasons: list[str] = Field(default_factory=list)


class ReportOut(BaseModel):
    sign_off: str
    source_count: int
    successful: int
    failed: int
    skipped: int
    destination_count: int
    checks: dict[str, bool]
    outcomes: list[OutcomeOut]


def _summary(database_url: str) -> dict[str, int | str]:
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        count = session.scalar(select(func.count()).select_from(Customer)) or 0
    return {"status": "ok", "customers": int(count)}


@app.get("/health")
def health() -> dict[str, int | str]:
    return _summary(DEFAULT_DATABASE)


@app.post("/migrate", response_model=ReportOut)
def run_migration(body: MigrateIn) -> ReportOut:
    source = Path(body.source)
    if not source.is_file():
        raise HTTPException(status_code=404, detail="Source file not found")
    report = migrate(source, body.database_url, reset=body.reset)
    write_report(report, REPORT_DIR)
    append_log(report, LOG_PATH)
    return ReportOut(**report.to_dict())
