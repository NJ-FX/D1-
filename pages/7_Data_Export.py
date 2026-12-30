import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
import math
import zipfile

import streamlit as st
from sqlalchemy import delete, select

from database.connection import SessionLocal, init_db
from database.models import Activity, Customer


init_db()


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


def read_csv_rows(archive, accepted_names, required_fields, label):
    members = {}

    for member_name in archive.namelist():
        basename = member_name.replace("\\", "/").rsplit("/", 1)[-1].lower()
        if basename:
            members[basename] = member_name

    archive_member = next(
        (
            members[name.lower()]
            for name in accepted_names
            if name.lower() in members
        ),
        None,
    )

    if archive_member is None:
        raise ValueError(f"The backup is missing the {label} CSV file.")

    text = archive.read(archive_member).decode("utf-8-sig")
    reader = csv.DictReader(StringIO(text))

    if not reader.fieldnames:
        raise ValueError(f"The {label} CSV is empty or has no header row.")

    reader.fieldnames = [
        header.strip() if header else ""
        for header in reader.fieldnames
    ]

    missing_fields = required_fields.difference(reader.fieldnames)
    if missing_fields:
        raise ValueError(
            f"The {label} CSV is missing required columns: "
            f"{', '.join(sorted(missing_fields))}."
        )

    return [
        row
        for row in reader
        if row
        and any(
            str(value or "").strip()
            for key, value in row.items()
            if key is not None
        )
    ]


def parse_positive_int(value, label):
    try:
        number = int((value or "").strip())
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} must be a whole number.") from error

    if number < 1:
        raise ValueError(f"{label} must be greater than zero.")

    return number


def parse_datetime(value, label, default=None):
    raw_value = (value or "").strip()

    if not raw_value:
        return default

    try:
        parsed = datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{label} contains an invalid date or time.") from error

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed


def parse_revenue(value, label):
    raw_value = (value or "").strip()

    if not raw_value:
        return 0.0

    try:
        revenue = float(raw_value)
    except ValueError as error:
        raise ValueError(f"{label} must be a number.") from error

    if not math.isfinite(revenue):
        raise ValueError(f"{label} must be a valid number.")

    return revenue


def parse_boolean(value, label):
    raw_value = (value or "").strip().lower()

    if raw_value in {"", "false", "0", "no"}:
        return False

    if raw_value in {"true", "1", "yes"}:
        return True

    raise ValueError(f"{label} must be true or false.")


def optional_text(row, field_name):
    value = row.get(field_name)
    return value if value not in (None, "") else None


def parse_customer_rows(rows):
    parsed_customers = []
    customer_ids = set()

    for row_number, row in enumerate(rows, start=2):
        label = f"Customer row {row_number}"
        customer_id = parse_positive_int(row.get("id"), f"{label} ID")

        if customer_id in customer_ids:
            raise ValueError(f"{label} has a duplicate customer ID.")

        customer_name = (row.get("customer_name") or "").strip()
        if not customer_name:
            raise ValueError(f"{label} is missing the customer name.")

        revenue = parse_revenue(row.get("revenue"), f"{label} revenue")
        now = datetime.now(timezone.utc)

        parsed_customers.append(
            {
                "id": customer_id,
                "customer_name": customer_name,
                "company": optional_text(row, "company"),
                "email": optional_text(row, "email"),
                "phone": optional_text(row, "phone"),
                "status": (row.get("status") or "").strip() or "New Lead",
                "acquisition_source": optional_text(row, "acquisition_source"),
                "trading_markets": optional_text(row, "trading_markets"),
                "plan": optional_text(row, "plan"),
                "revenue": revenue,
                "notes": optional_text(row, "notes"),
                "date_added": parse_datetime(
                    row.get("date_added"),
                    f"{label} date added",
                    default=now,
                ),
                "acquisition_date": parse_datetime(
                    row.get("acquisition_date"),
                    f"{label} acquisition date",
                ),
                "last_contacted": parse_datetime(
                    row.get("last_contacted"),
                    f"{label} last contacted date",
                ),
                "next_follow_up": parse_datetime(
                    row.get("next_follow_up"),
                    f"{label} next follow-up date",
                ),
                "is_archived": parse_boolean(
                    row.get("is_archived"),
                    f"{label} archived value",
                ),
            }
        )

        customer_ids.add(customer_id)

    return parsed_customers, customer_ids


def parse_activity_rows(rows, customer_ids):
    parsed_activities = []
    activity_ids = set()

    for row_number, row in enumerate(rows, start=2):
        label = f"Activity row {row_number}"
        activity_id = parse_positive_int(row.get("id"), f"{label} ID")
        customer_id = parse_positive_int(
            row.get("customer_id"),
            f"{label} customer ID",
        )

        if activity_id in activity_ids:
            raise ValueError(f"{label} has a duplicate activity ID.")

        if customer_id not in customer_ids:
            raise ValueError(
                f"{label} refers to a customer that is not in this backup."
            )

        activity_type = (row.get("activity_type") or "").strip()
        description = row.get("description") or ""

        if not activity_type:
            raise ValueError(f"{label} is missing the activity type.")

        if not description.strip():
            raise ValueError(f"{label} is missing the description.")

        parsed_activities.append(
            {
                "id": activity_id,
                "customer_id": customer_id,
                "activity_type": activity_type,
                "description": description,
                "created_at": parse_datetime(
                    row.get("created_at"),
                    f"{label} date",
                    default=datetime.now(timezone.utc),
                ),
            }
        )

        activity_ids.add(activity_id)

    return parsed_activities


st.title("Data Export and Restore")
st.caption("Download a current backup or restore records from a backup ZIP.")

with SessionLocal() as db:
    current_customers = db.scalars(
        select(Customer).order_by(Customer.id)
    ).all()

    current_activities = db.scalars(
        select(Activity).order_by(Activity.id)
    ).all()


customer_csv = model_to_csv(Customer, current_customers)
activity_csv = model_to_csv(Activity, current_activities)

backup_buffer = BytesIO()

with zipfile.ZipFile(
    backup_buffer,
    mode="w",
    compression=zipfile.ZIP_DEFLATED,
) as backup:
    backup.writestr("customers.csv", customer_csv)
    backup.writestr("activities.csv", activity_csv)


customers_column, activities_column = st.columns(2)
customers_column.metric("Customers", len(current_customers))
activities_column.metric("Activities", len(current_activities))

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

st.caption(
    "Backup files include customer contact details, notes, and activity "
    "descriptions. Keep downloaded files somewhere secure."
)

st.divider()
st.subheader("Restore from a backup")
st.write(
    "Upload the ZIP backup. The app will preview its record counts before "
    "it changes anything."
)

uploaded_backup = st.file_uploader(
    "Choose a logbook backup ZIP",
    type=["zip"],
    key="restore_backup",
)

if uploaded_backup is not None:
    try:
        with zipfile.ZipFile(BytesIO(uploaded_backup.getvalue())) as archive:
            customer_rows = read_csv_rows(
                archive,
                accepted_names=("customers.csv", "customer.csv"),
                required_fields={"id", "customer_name"},
                label="customer",
            )

            activity_rows = read_csv_rows(
                archive,
                accepted_names=("activities.csv", "activity.csv"),
                required_fields={
                    "id",
                    "customer_id",
                    "activity_type",
                    "description",
                },
                label="activity",
            )

        restore_customers, restore_customer_ids = parse_customer_rows(
            customer_rows
        )
        restore_activities = parse_activity_rows(
            activity_rows,
            restore_customer_ids,
        )

        st.success("Backup preview is ready.")
        st.write(
            f"Current database: **{len(current_customers)} customers** and "
            f"**{len(current_activities)} activities**."
        )
        st.write(
            f"Uploaded backup: **{len(restore_customers)} customers** and "
            f"**{len(restore_activities)} activities**."
        )

        if restore_customers:
            st.caption("Customer preview (up to 10 records):")
            st.dataframe(
                [
                    {
                        "ID": customer["id"],
                        "Customer": customer["customer_name"],
                        "Status": customer["status"],
                    }
                    for customer in restore_customers[:10]
                ],
                hide_index=True,
                width="stretch",
            )

        if not restore_customers and not restore_activities:
            st.error(
                "This backup contains no records. Restore is disabled so an "
                "empty file cannot clear the logbook."
            )
        else:
            st.warning(
                "Restoring replaces all current customer and activity records. "
                "Download a fresh backup above first if you need to keep the "
                "current records."
            )

            confirmation = st.text_input(
                "Type RESTORE to enable the restore button",
                key="restore_confirmation",
            )

            if st.button(
                "Replace current records with this backup",
                icon=":material/warning:",
                disabled=confirmation.strip() != "RESTORE",
            ):
                try:
                    with SessionLocal.begin() as db:
                        db.execute(delete(Activity))
                        db.execute(delete(Customer))

                        db.add_all(
                            Customer(**customer)
                            for customer in restore_customers
                        )
                        db.add_all(
                            Activity(**activity)
                            for activity in restore_activities
                        )

                    st.success(
                        "Restore completed. The customer and activity records "
                        "now match the uploaded backup."
                    )
                except Exception:
                    st.error(
                        "Restore did not complete. The database transaction "
                        "was rolled back; the existing records should remain."
                    )

    except (
        zipfile.BadZipFile,
        csv.Error,
        UnicodeDecodeError,
        ValueError,
    ) as error:
        st.error(f"That backup could not be restored: {error}")