import csv
from datetime import datetime

from sqlalchemy import func, select

from database.connection import ROOT_DIR, SessionLocal
from database.models import Customer


LEGACY_CSV_PATH = ROOT_DIR / "customer_logbook.csv"


def _optional_text(value):
    text = str(value or "").strip()
    return text or None


def _parse_datetime(value):
    text = _optional_text(value)

    if not text:
        return None

    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_revenue(value, row_number):
    text = _optional_text(value)

    if not text:
        return 0.0

    text = (
        text.replace(",", "")
        .replace("€", "")
        .replace("£", "")
        .replace("$", "")
        .strip()
    )

    try:
        return float(text)
    except ValueError as error:
        raise ValueError(
            f"Invalid revenue value on row {row_number} of "
            f"{LEGACY_CSV_PATH.name}."
        ) from error


def import_legacy_csv_if_database_empty():
    """Import the existing dashboard CSV only when the customer table is empty."""
    if not LEGACY_CSV_PATH.is_file():
        print("Legacy CSV import skipped: customer_logbook.csv not found")
        return 0

    with SessionLocal() as db:
        existing_count = db.scalar(
            select(func.count()).select_from(Customer)
        ) or 0

        if existing_count:
            print(f"Legacy CSV import skipped: database already has {existing_count} customer rows")
            return 0

        with LEGACY_CSV_PATH.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:
            reader = csv.DictReader(csv_file)

            if "customer_name" not in (reader.fieldnames or []):
                raise ValueError(
                    f"{LEGACY_CSV_PATH.name} must contain a "
                    "'customer_name' column."
                )

            imported_count = 0

            for row_number, row in enumerate(reader, start=2):
                customer_name = _optional_text(row.get("customer_name"))

                if not customer_name:
                    continue

                status = _optional_text(row.get("status")) or "New Lead"

                if status.casefold() in {
                    "closed client",
                    "active client",
                    "closed customer",
                }:
                    status = "Customer"

                customer_data = {
                    "customer_name": customer_name,
                    "company": _optional_text(row.get("company")),
                    "email": _optional_text(row.get("email")),
                    "phone": _optional_text(row.get("phone")),
                    "status": status,
                    "acquisition_source": _optional_text(
                        row.get("acquisition_source")
                    ),
                    "trading_markets": _optional_text(
                        row.get("trading_markets")
                    ),
                    "plan": _optional_text(row.get("plan")),
                    "revenue": _parse_revenue(
                        row.get("revenue"),
                        row_number,
                    ),
                    "notes": _optional_text(row.get("notes")),
                    "acquisition_date": _parse_datetime(
                        row.get("acquisition_date")
                    ),
                }

                date_added = _parse_datetime(row.get("date_added"))

                if date_added:
                    customer_data["date_added"] = date_added

                db.add(Customer(**customer_data))
                imported_count += 1

        db.commit()
        print(f"Legacy CSV import completed: {imported_count} customer rows imported")
        return imported_count
        