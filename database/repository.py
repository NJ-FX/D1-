
from sqlalchemy import select, desc

from database.connection import SessionLocal
from database.models import Customer, Activity


# ============================================================
# CUSTOMER OPERATIONS
# ============================================================

def create_customer(customer_data):

    with SessionLocal() as db:

        customer = Customer(**customer_data)

        db.add(customer)
        db.commit()
        db.refresh(customer)

        return customer.id


def get_customer(customer_id):

    with SessionLocal() as db:

        return db.get(Customer, customer_id)


def get_all_customers(include_archived=False):

    with SessionLocal() as db:

        query = select(Customer)

        if not include_archived:
            query = query.where(
                Customer.is_archived.is_(False)
            )

        query = query.order_by(desc(Customer.date_added))

        return list(db.scalars(query).all())


def update_customer(customer_id, updates):

    with SessionLocal() as db:

        customer = db.get(Customer, customer_id)

        if customer is None:
            return False

        for key, value in updates.items():

            if key == "id":
                continue

            if hasattr(Customer, key):
                setattr(customer, key, value)

        db.commit()

        return True


def archive_customer(customer_id):

    return update_customer(
        customer_id,
        {"is_archived": True}
    )


# ============================================================
# ACTIVITY OPERATIONS
# ============================================================

def add_activity(customer_id, activity_type, description):

    with SessionLocal() as db:

        customer = db.get(Customer, customer_id)

        if customer is None:
            return None

        activity = Activity(
            customer_id=customer_id,
            activity_type=activity_type,
            description=description,
        )

        db.add(activity)
        db.flush()
        customer.last_contacted = activity.created_at
        db.commit()
        db.refresh(activity)

        return activity.id


def get_customer_activities(customer_id):

    with SessionLocal() as db:

        query = (
            select(Activity)
            .where(Activity.customer_id == customer_id)
            .order_by(desc(Activity.created_at))
        )

        return list(db.scalars(query).all())
