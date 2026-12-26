
from datetime import datetime
from database import repository


# ============================================================
# CUSTOMER VALIDATION
# ============================================================

def validate_customer(data):

    name = str(data.get("customer_name", "")).strip()

    if not name:
        raise ValueError("Customer name is required.")

    email = data.get("email")

    if email:
        email = email.strip().lower()

        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")

    revenue = data.get("revenue", 0)

    try:
        revenue = float(revenue or 0)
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


# ============================================================
# CREATE CUSTOMER
# ============================================================

def create_customer(data):

    validated = validate_customer(data)

    return repository.create_customer(validated)


# ============================================================
# RETRIEVE CUSTOMERS
# ============================================================

def get_customers(include_archived=False):

    return repository.get_all_customers(
        include_archived=include_archived
    )


def get_customer(customer_id):

    return repository.get_customer(customer_id)


# ============================================================
# UPDATE CUSTOMER
# ============================================================

def update_customer(customer_id, updates):

    validated = validate_customer({
        **updates,
        "customer_name": updates.get("customer_name", "Customer"),
    })

    return repository.update_customer(
        customer_id,
        validated
    )


# ============================================================
# ARCHIVE CUSTOMER
# ============================================================

def archive_customer(customer_id):

    return repository.archive_customer(customer_id)


# ============================================================
# CUSTOMER INTERACTION HISTORY
# ============================================================

def record_interaction(
    customer_id,
    interaction_type,
    description
):

    if not description.strip():
        raise ValueError("Interaction description cannot be empty.")

    allowed_types = [
        "Call",
        "Email",
        "Meeting",
        "Message",
        "Other",
    ]

    if interaction_type not in allowed_types:
        raise ValueError("Invalid interaction type.")

    return repository.add_activity(
        customer_id,
        interaction_type,
        description.strip()
    )


def get_interaction_history(customer_id):

    return repository.get_customer_activities(customer_id)


# ============================================================
# CUSTOMER SEGMENTATION
# ============================================================

def filter_customers(customers, status=None, search=None):

    results = customers

    if status and status != "All":
        results = [
            customer for customer in results
            if customer.status == status
        ]

    if search:
        search = search.lower().strip()

        results = [
            customer for customer in results
            if search in customer.customer_name.lower()
            or search in (customer.email or "").lower()
            or search in (customer.company or "").lower()
        ]

    return results
