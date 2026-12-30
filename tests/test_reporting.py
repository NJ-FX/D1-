"""Run from the repo root with python -m unittest discover -s tests."""

import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

from database import connection, repository
from services import customer_service


ROOT = Path(__file__).resolve().parents[1]
PAGES = ("1_Dashboard", "2_Customers", "3_Sales_Pipeline", "5_Analytics")


class ReportingTests(unittest.TestCase):
    def setUp(self):
        # Share one in-memory SQLite connection with Streamlit's script threads.
        engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.addCleanup(engine.dispose)
        connection.Base.metadata.create_all(engine)
        self.enterContext(patch.object(repository, "SessionLocal", sessionmaker(engine)))
        # Skip startup entirely, including the legacy CSV import.
        self.enterContext(patch.object(connection, "init_db"))
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
        self.assertFalse(self.app.exception)

    def add(self, status, revenue=0, **fields):
        return customer_service.create_customer({
            "customer_name": "Example " + status.strip(),
            "status": status,
            "revenue": revenue,
            **fields,
        })

    def show(self, page):
        self.app.switch_page(f"pages/{page}.py").run()
        self.assertFalse(self.app.exception)

    def select(self, label):
        return next(box for box in self.app.selectbox if box.label == label)

    def check_counts(self, total, prospects, converted):
        self.assertFalse(self.app.exception)
        metrics = {m.label: m.value for m in self.app.metric}
        self.assertEqual(metrics["Total Contacts"], str(total))
        self.assertEqual(metrics["Open Prospects"], str(prospects))
        self.assertEqual(metrics["Converted Customers"], str(converted))
        return metrics

    def check_pages(self, total, prospects, converted, revenue, rate, archived=0):
        for page in PAGES:
            with self.subTest(page=page):
                self.show(page)
                metrics = self.check_counts(total, prospects, converted)
                if page in ("1_Dashboard", "5_Analytics"):
                    self.assertEqual(metrics["Recorded Customer Revenue"], revenue)
                    self.assertTrue(any(
                        f"Conversion Rate: {rate}" in c.value for c in self.app.caption
                    ))
                elif page == "2_Customers":
                    self.assertEqual(metrics["Archived"], str(archived))
                else:
                    self.assertEqual(metrics["Conversion Rate"], rate)

    def test_stage_changes(self):
        self.add("Customer", 10)
        self.add("Customer", 20)
        lead = self.add("New Lead", 60)
        self.check_pages(3, 1, 2, "€30.00", "66.7%")
        for stage in ("Trial", "Customer"):
            self.show("3_Sales_Pipeline")
            self.select("Select customer").select(f"Example New Lead (ID: {lead})").run()
            self.select("New sales stage").select(stage)
            self.app.form_submit_button[0].click().run()
            self.assertFalse(self.app.exception)
            self.assertEqual(customer_service.get_customer(lead).status, stage)
            if stage == "Trial":
                self.check_pages(3, 1, 2, "€30.00", "66.7%")
            else:
                self.check_pages(3, 0, 3, "€90.00", "100.0%")

    def test_legacy_stages_filters_and_archives(self):
        self.add(" Closed Client ", 20)
        self.add("active CLIENT", 30)
        legacy = self.add(" CLOSED customer ", 10)
        for stage in (" contacted ", "QUALIFIED", " TrIaL ", " LOST "):
            self.add(stage, 999)
        self.add("Customer", 999, is_archived=True)
        self.add("New Lead", is_archived=True)
        self.check_pages(7, 3, 3, "€60.00", "42.9%", archived=2)
        self.show("3_Sales_Pipeline")
        self.select("Select customer").select(f"Example CLOSED customer (ID: {legacy})").run()
        self.assertEqual(self.select("New sales stage").value, "Customer")
        self.app.form_submit_button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(customer_service.get_customer(legacy).status, " CLOSED customer ")
        for page, label in (
            ("3_Sales_Pipeline", "Filter by stage"),
            ("2_Customers", "Filter by status"),
        ):
            self.show(page)
            self.select(label).select("Customer").run()
            self.assertFalse(self.app.exception)
            self.assertEqual(len(self.app.dataframe[0].value), 3)
        self.app.checkbox[0].check().run()
        self.assertEqual(self.check_counts(7, 3, 3)["Archived"], "2")
        self.assertEqual(len(self.app.dataframe[0].value), 4)
        self.select("Select customer").select(f"Example CLOSED customer (ID: {legacy})").run()
        self.assertEqual(self.select("Status").value, "Customer")
        save = next(b for b in self.app.form_submit_button if b.label == "Save Changes")
        save.click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(customer_service.get_customer(legacy).status, " CLOSED customer ")

    def test_period_filter(self):
        now = datetime.now(timezone.utc)
        self.add("Customer", 70, date_added=now - timedelta(days=40))
        self.add("Trial", date_added=now)
        self.show("5_Analytics")
        self.select("Reporting period").select("Last 30 days").run()
        self.assertEqual(self.check_counts(1, 1, 0)["Recorded Customer Revenue"], "€0.00")
        self.select("Reporting period").select("Last 90 days").run()
        self.assertEqual(self.check_counts(2, 1, 1)["Recorded Customer Revenue"], "€70.00")

    def test_empty_and_archived_only(self):
        self.check_pages(0, 0, 0, "€0.00", "0.0%")
        self.add("Customer", 70, is_archived=True)
        self.check_pages(0, 0, 0, "€0.00", "0.0%", archived=1)

    def test_dashboard_to_customer_activity_and_followup(self):
        now = datetime.now()
        target = self.add("Trial", next_follow_up=now - timedelta(days=2))
        other = self.add("Trial", next_follow_up=now)
        self.add("Lost", next_follow_up=now)
        self.add("Customer", next_follow_up=now, is_archived=True)
        self.show("1_Dashboard")
        self.assertEqual(
            [b.key for b in self.app.button if b.label == "Open profile"],
            [f"profile_{target}", f"profile_{other}"],
        )
        self.app.button(key=f"profile_{target}").click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.select("Select customer").value, f"Example Trial (ID: {target})")

        form = self.app.form(f"activity_{target}")
        form.text_area[0].set_value("Agreed to a second call")
        form.form_submit_button[0].click().run()
        self.assertFalse(self.app.exception)
        history = customer_service.get_interaction_history(target)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].activity_type, "Call")
        self.assertEqual(customer_service.get_customer(target).last_contacted, history[0].created_at)
        self.assertIsNone(customer_service.get_customer(other).last_contacted)

        planned = (now + timedelta(days=10)).replace(hour=11, minute=30, second=0, microsecond=0)
        form = self.app.form(f"followup_{target}")
        form.date_input[0].set_value(planned.date())
        form.time_input[0].set_value(planned.time())
        form.form_submit_button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(customer_service.get_customer(target).next_follow_up, planned)
        self.assertEqual(customer_service.get_customer(other).next_follow_up, now)
        self.show("1_Dashboard")
        self.assertEqual([b.key for b in self.app.button if b.label == "Open profile"],
                         [f"profile_{other}"])
