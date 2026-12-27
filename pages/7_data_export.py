import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
import zipfile

import streamlit as st
from sqlalchemy import select

from database.connection import SessionLocal, init_db
from database.models import Activity, Customer


init_db()

st.title("Data Export")
st.caption("Download a current copy of the logbook records.")

st.info(
    "The backup includes all customer records and activity records "
    "currently stored in the database."
)
st.caption(
    "The downloaded file contains customer contact details, notes, "
    "and activity descriptions. Keep it somewhere secure."
)


def model_to_csv(model, records):
    fieldnames = [column.name for column in model.__table__.columns]
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for record in records:
        writer.writerow(
            {fieldname: getattr(record, fieldname) for fieldname in fieldnames}
        )

    return output.getvalue().encode("utf-8-sig")


with SessionLocal() as db:
    customers = db.scalars(
        select(Customer).order_by(Customer.id)
    ).all()

    activities = db.scalars(
        select(Activity).order_by(Activity.id)
    ).all()


customer_csv = model_to_csv(Customer, customers)
activity_csv = model_to_csv(Activity, activities)

backup_buffer = BytesIO()

with zipfile.ZipFile(
    backup_buffer,
    mode="w",
    compression=zipfile.ZIP_DEFLATED,
) as backup:
    backup.writestr("customers.csv", customer_csv)
    backup.writestr("activities.csv", activity_csv)


customers_column, activities_column = st.columns(2)
customers_column.metric("Customers", len(customers))
activities_column.metric("Activities", len(activities))

backup_filename = (
    "d1_logbook_backup_"
    f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M_UTC')}.zip"
)

st.download_button(
    label="Download full logbook backup",
    data=backup_buffer.getvalue(),
    file_name=backup_filename,
    mime="application/zip",
    width="stretch",
)