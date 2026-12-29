
from database import repository
from services.reporting import reporting_stage


def validate_customer(data):

    name = str(data.get("customer_name", "")).strip()

    if not name:
        raise ValueError("Customer name is required.")

    email = data.get("email")

    if email:
        email = email.strip().lower()

        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")

    try:
        revenue = float(data.get("revenue") or 0)
    except (TypeError, ValueError):
        raise ValueError("Revenue must be a valid number.")

    if revenue < 0:
        raise ValueError("Revenue cannot be negative.")

    return {
        **data,
        "customer_name": name,
        "email": email or None,
        "revenue": revenue,
    }


def create_customer(data):
    return repository.create_customer(validate_customer(data))


def get_customers(include_archived=False):
    return repository.get_all_customers(include_archived)


def get_customer(customer_id):
    return repository.get_customer(customer_id)


def update_customer(customer_id, updates):

    existing = repository.get_customer(customer_id)

    if existing is None:
        return False

    current_data = {
        "customer_name": existing.customer_name,
        "email": existing.email,
        "revenue": existing.revenue,
    }

    merged_data = {**current_data, **updates}
    validated = validate_customer(merged_data)

    allowed_fields = {
        "customer_name", "company", "email", "phone",
        "status", "acquisition_source", "trading_markets",
        "plan", "revenue", "notes", "date_added",
        "acquisition_date", "last_contacted",
        "next_follow_up", "is_archived"
    }

    safe_updates = {
        key: value
        for key, value in {**updates, **{
            key: validated[key]
            for key in ("customer_name", "email", "revenue")
            if key in updates
        }}.items()
        if key in allowed_fields
    }

    return repository.update_customer(customer_id, safe_updates)


def archive_customer(customer_id):
    return repository.archive_customer(customer_id)


def record_interaction(customer_id, interaction_type, description):

    if not description or not description.strip():
        raise ValueError("Interaction description cannot be empty.")

    allowed_types = ["Call", "Email", "Meeting", "Message", "Other"]

    if interaction_type not in allowed_types:
        raise ValueError("Invalid interaction type.")

    return repository.add_activity(
        customer_id, interaction_type, description.strip()
    )


def get_interaction_history(customer_id):
    return repository.get_customer_activities(customer_id)


def filter_customers(customers, status=None, search=None):

    results = customers

    if status and status != "All":
        results = [
            c for c in results if reporting_stage(c.status) == status
        ]

    if search:
        search = search.lower().strip()

        results = [
            c for c in results
            if search in c.customer_name.lower()
            or search in (c.email or "").lower()
            or search in (c.company or "").lower()
        ]

    return results
