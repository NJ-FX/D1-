"""No-cost, rules-based sales assistance for the D1 customer logbook.

The service uses existing customer fields and clear, editable rules. It does
not call an AI model or send customer data outside the app.
"""

from datetime import date, datetime, timedelta
from typing import Iterable


DEFAULT_STALE_DAYS = 14

PRIORITY_ORDER = {
    "Urgent": 0,
    "High": 1,
    "Needs attention": 2,
    "Needs scheduling": 3,
    "On track": 4,
}


def _get_value(customer, field, default=None):
    """Read a field from either a customer object or a dictionary."""
    if isinstance(customer, dict):
        return customer.get(field, default)

    return getattr(customer, field, default)


def _as_date(value):
    """Convert a date or datetime value to a date."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    return None


def _today(value=None):
    """Return a date for comparisons, using today when none is supplied."""
    return _as_date(value) or date.today()


def _customer_status(customer):
    return str(_get_value(customer, "status", "") or "").strip()


def get_next_step(
    customer,
    today=None,
    stale_after_days=DEFAULT_STALE_DAYS,
):
    """Give one practical next step using the customer's recorded dates."""
    current_day = _today(today)
    status = _customer_status(customer)
    status_key = status.casefold()

    if status_key == "lost":
        return "No routine outreach is recommended for a Lost lead."

    follow_up_date = _as_date(
        _get_value(customer, "next_follow_up")
    )
    last_contact_date = _as_date(
        _get_value(customer, "last_contacted")
    )

    if follow_up_date and follow_up_date < current_day:
        overdue_days = (current_day - follow_up_date).days
        return (
            f"Contact today: the planned follow-up is {overdue_days} "
            "day(s) overdue. Record the outcome and set the next date."
        )

    if follow_up_date:
        days_until_due = (follow_up_date - current_day).days

        if days_until_due <= 7:
            if days_until_due == 0:
                timing = "today"
            elif days_until_due == 1:
                timing = "tomorrow"
            else:
                timing = f"in {days_until_due} days"

            return (
                f"Prepare for the scheduled follow-up {timing}. "
                "Record the outcome afterward."
            )

    if status_key == "new lead" and last_contact_date is None:
        return (
            "Make the first outreach attempt, then record the contact "
            "and set a follow-up date."
        )

    if last_contact_date is None:
        return (
            "Confirm the last-contact date, then record it and set a "
            "follow-up date."
        )

    days_since_contact = (current_day - last_contact_date).days

    if days_since_contact >= stale_after_days:
        return (
            f"Review this record and consider a check-in. No contact is "
            f"recorded in {days_since_contact} days; update the contact "
            "date and set the next follow-up."
        )

    if follow_up_date is None:
        return "Set a next follow-up date so this record stays in the queue."

    stage_steps = {
        "contacted": (
            "Check whether the prospect needs more information and agree "
            "on a next contact date."
        ),
        "qualified": (
            "Confirm the prospect's requirements and decision timeline, "
            "then schedule the next conversation."
        ),
        "trial": (
            "Check how the trial is progressing, record any feedback, "
            "and agree on the next step."
        ),
        "customer": (
            "Review whether the customer needs anything from the team "
            "and record the next relationship check-in."
        ),
    }

    return stage_steps.get(
        status_key,
        "Review the record and confirm the next useful action and follow-up date.",
    )


def build_action_queue(
    customers: Iterable,
    today=None,
    stale_after_days=DEFAULT_STALE_DAYS,
):
    """Return active customers ordered by explicit follow-up rules.

    Each returned dictionary includes the reason for its priority and a
    suggested next step. Lost and archived customers are omitted.
    """
    if stale_after_days < 1:
        raise ValueError("stale_after_days must be at least 1.")

    current_day = _today(today)
    queue_items = []

    for customer in customers:
        status = _customer_status(customer)
        is_archived = bool(_get_value(customer, "is_archived", False))

        if is_archived or status.casefold() == "lost":
            continue

        follow_up_date = _as_date(
            _get_value(customer, "next_follow_up")
        )
        last_contact_date = _as_date(
            _get_value(customer, "last_contacted")
        )

        days_until_follow_up = (
            (follow_up_date - current_day).days
            if follow_up_date
            else None
        )
        days_since_contact = (
            (current_day - last_contact_date).days
            if last_contact_date
            else None
        )

        if follow_up_date and days_until_follow_up < 0:
            priority = "Urgent"
            reason = (
                f"Follow-up is overdue by {abs(days_until_follow_up)} day(s)."
            )
        elif follow_up_date and days_until_follow_up <= 7:
            priority = "High"

            if days_until_follow_up == 0:
                reason = "Follow-up is due today."
            elif days_until_follow_up == 1:
                reason = "Follow-up is due tomorrow."
            else:
                reason = (
                    f"Follow-up is due in {days_until_follow_up} days."
                )
        elif (
            status.casefold() == "new lead"
            and last_contact_date is None
        ):
            priority = "High"
            reason = "New lead has no contact date recorded."
        elif last_contact_date is None:
            priority = "Needs attention"
            reason = "No last-contact date is recorded."
        elif days_since_contact >= stale_after_days:
            priority = "Needs attention"
            reason = (
                f"No contact is recorded in {days_since_contact} days."
            )
        elif follow_up_date is None:
            priority = "Needs scheduling"
            reason = "No next follow-up date is recorded."
        else:
            priority = "On track"
            reason = "No overdue follow-up is recorded."

        customer_name = str(
            _get_value(customer, "customer_name", "") or "Unnamed customer"
        )
        company = str(_get_value(customer, "company", "") or "")

        row = {
            "customer_id": _get_value(customer, "id"),
            "customer_name": customer_name,
            "company": company,
            "status": status or "Unknown",
            "priority": priority,
            "reason": reason,
            "next_step": get_next_step(
                customer,
                today=current_day,
                stale_after_days=stale_after_days,
            ),
            "next_follow_up": (
                follow_up_date.isoformat()
                if follow_up_date
                else "Not set"
            ),
            "days_until_follow_up": days_until_follow_up,
            "last_contacted": (
                last_contact_date.isoformat()
                if last_contact_date
                else "Not recorded"
            ),
            "days_since_contact": days_since_contact,
        }

        sort_date = follow_up_date or date.max
        sort_key = (
            PRIORITY_ORDER[priority],
            sort_date,
            customer_name.casefold(),
        )
        queue_items.append((sort_key, row))

    queue_items.sort(key=lambda item: item[0])
    return [row for _, row in queue_items]


def build_outreach_template(customer):
    """Return a simple editable email template based on the recorded stage."""
    status = _customer_status(customer)
    status_key = status.casefold()
    customer_name = str(
        _get_value(customer, "customer_name", "") or ""
    ).strip()

    greeting = f"Hello {customer_name}," if customer_name else "Hello,"

    templates = {
        "new lead": (
            "Introduction",
            "I’m reaching out to introduce myself and see whether a brief "
            "conversation about your current priorities would be useful. "
            "If so, please share a convenient time.",
        ),
        "contacted": (
            "Following up",
            "I’m following up to see whether you have questions or need "
            "anything else from me. If useful, we can arrange a brief "
            "conversation at a convenient time.",
        ),
        "qualified": (
            "Next steps",
            "I’m checking in to see whether a further conversation would "
            "be useful. Please let me know what timing works for you.",
        ),
        "trial": (
            "Checking in",
            "I’m checking in to see how the trial is going and whether "
            "questions have come up. Let me know if a brief review would "
            "be useful.",
        ),
        "customer": (
            "Customer check-in",
            "I’m checking in to see how things are going and whether there "
            "is anything you need from our team.",
        ),
    }

    subject, message = templates.get(
        status_key,
        (
            "Following up",
            "I’m checking in to see whether a brief conversation would be "
            "useful. Please let me know what timing works for you.",
        ),
    )

    return {
        "subject": subject,
        "body": (
            f"{greeting}\n\n"
            f"{message}\n\n"
            "Best,\n"
            "[Your name]"
        ),
    }
    