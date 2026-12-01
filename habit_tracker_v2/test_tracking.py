
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate, nowdate

from habit_tracker_v2.tracking import (
    get_completion_count,
    period_start,
    set_check,
)


class IntegrationTestTracking(IntegrationTestCase):

    def create_habit(self, frequency="Daily", **extra):
        values = {
            "doctype": "Habit",
            "habit_name": "Tracking Test Habit",
            "frequency": frequency,
            "is_active": 1,
            **extra,
        }

        habit = frappe.get_doc(values)
        habit.insert(ignore_permissions=True)
        return habit

    def test_daily_completion_can_be_recorded_only_once(self):
        habit = self.create_habit(
            frequency="Daily",
            daily_time="08:30:00",
        )

        set_check(habit.name, True)
        set_check(habit.name, True)

        today = getdate(nowdate())

        self.assertEqual(
            frappe.db.count(
                "Habit Completion",
                filters={
                    "habit": habit.name,
                    "completed_on": today,
                },
            ),
            1,
        )

    def test_daily_completion_can_be_removed(self):
        habit = self.create_habit(
            frequency="Daily",
            daily_time="08:30:00",
        )

        set_check(habit.name, True)
        set_check(habit.name, False)

        today = getdate(nowdate())

        self.assertEqual(
            frappe.db.count(
                "Habit Completion",
                filters={
                    "habit": habit.name,
                    "completed_on": today,
                },
            ),
            0,
        )

    def test_weekly_completion_count_uses_current_week(self):
        habit = self.create_habit(
            frequency="Weekly",
            weekly_target=3,
        )

        set_check(habit.name, True)

        today = getdate(nowdate())

        self.assertEqual(
            get_completion_count(habit, today),
            1,
        )

    def test_monthly_completion_count_uses_current_month(self):
        habit = self.create_habit(
            frequency="Monthly",
            monthly_target=10,
        )

        set_check(habit.name, True)

        today = getdate(nowdate())

        self.assertEqual(
            get_completion_count(habit, today),
            1,
        )

    def test_inactive_habit_cannot_be_completed(self):
        habit = self.create_habit(
            frequency="Daily",
            daily_time="08:30:00",
        )

        habit.is_active = 0
        habit.save(ignore_permissions=True)

        with self.assertRaises(frappe.ValidationError):
            set_check(habit.name, True)
