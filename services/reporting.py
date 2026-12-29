"""Shared contact reporting. Stored customer statuses are never modified here."""

import pandas as pd


OPEN_STAGES = ("New Lead", "Contacted", "Qualified", "Trial")
FUNNEL_STAGES = (*OPEN_STAGES, "Customer")
STAGES = (*FUNNEL_STAGES, "Lost")
_STAGE_NAMES = {
    **{stage.casefold(): stage for stage in STAGES},
    "closed client": "Customer",
    "active client": "Customer",
    "closed customer": "Customer",
}


def reporting_stage(status: str | None) -> str:
    stage = (status or "").strip()
    return _STAGE_NAMES.get(stage.casefold(), stage or "Unknown")


def contact_frame(customers, *fields: str) -> pd.DataFrame:
    """Include all unarchived contacts, with optional fields for page-specific views."""
    rows = (
        (reporting_stage(c.status), c.revenue, *(getattr(c, field) for field in fields))
        for c in customers if not c.is_archived
    )
    frame = pd.DataFrame(rows, columns=["status", "revenue", *fields])
    frame["revenue"] = pd.to_numeric(frame["revenue"], errors="coerce").fillna(0)
    return frame


class ContactSummary:
    """Summarize a contact frame after any reporting period filter."""

    def __init__(self, contacts: pd.DataFrame):
        counts = contacts["status"].value_counts()
        extra_stages = sorted(set(counts.index) - set(STAGES))
        self.stage_counts = counts.reindex([*STAGES, *extra_stages], fill_value=0)
        self.total_contacts = len(contacts)
        self.open_prospects = sum(int(self.stage_counts[s]) for s in OPEN_STAGES)
        self.converted_customers = int(self.stage_counts["Customer"])
        self.customer_revenue = float(
            contacts.loc[contacts["status"] == "Customer", "revenue"].sum()
        )
        self.average_revenue = (
            self.customer_revenue / self.converted_customers if self.converted_customers else 0
        )
        self.conversion_rate = (
            self.converted_customers / self.total_contacts * 100 if self.total_contacts else 0
        )

    def stage_data(self) -> pd.DataFrame:
        return self.stage_counts.rename_axis("Stage").reset_index(name="Contacts")
