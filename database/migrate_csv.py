
import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy import select, func

from database.connection import SessionLocal, init_db
from database.models import Customer


ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "customer_logbook.csv"


def parse_date(value):

    if not value:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


def migrate_customers():

    init_db()

    if not CSV_FILE.exists():
        return {"imported": 0, "message": "CSV file not found."}

    with SessionLocal() as db:

        existing = db.scalar(
            select(func.count()).select_from(Customer)
        )

        if existing:
            return {
                "imported": 0,
                "message": "Migration skipped: database already contains customers."
            }

        imported = 0

        with open(
            CSV_FILE,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                customer = Customer(
                    id=int(row["id"]) if row.get("id") else None,
                    customer_name=row.get("customer_name", "").strip(),
                    company=row.get("company") or None,
                    email=row.get("email") or None,
                    phone=row.get("phone") or None,
                    status=row.get("status") or "New Lead",
                    date_added=parse_date(row.get("date_added"))
                        or datetime.utcnow(),
                    acquisition_date=parse_date(
                        row.get("acquisition_date")
                    ),
                    plan=row.get("plan") or None,
                    revenue=float(row.get("revenue") or 0),
                    notes=row.get("notes") or None,
                )

                db.add(customer)
                imported += 1

        db.commit()

    return {
        "imported": imported,
        "message": "Customer migration completed successfully."
    }
