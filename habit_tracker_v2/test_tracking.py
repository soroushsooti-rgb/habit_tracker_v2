
from datetime import datetime, time, timedelta
from unittest import TestCase
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate, nowdate

from habit_tracker_v2.tracking import (
    get_completion_count,
    get_state,
    period_start,
    set_check,
)


class TestDailySchedule(TestCase):
    def test_state_opens_at_schedule_and_resets_at_midnight(self):
        habit = frappe._dict(
            name="daily",
            frequency="Daily",
            daily_time=timedelta(hours=8, minutes=30),
            is_active=1,
        )
        cases = [
            (datetime(2026, 12, 2, 8, 29, 59), False, 1000),
            (datetime(2026, 12, 2, 8, 30), True, 55_800_000),
            (datetime(2026, 12, 3, 0, 0), False, 30_600_000),
        ]
        for now, can_check, delay in cases:
            with (
                self.subTest(now=now),
                patch("habit_tracker_v2.tracking.now_datetime", return_value=now),
                patch("habit_tracker_v2.tracking.get_current_user", return_value="test@example.com"),
                patch("habit_tracker_v2.tracking.get_habits", side_effect=lambda: [habit.copy()]),
                patch("habit_tracker_v2.tracking.frappe") as framework,
            ):
                framework.db.exists.return_value = False
                framework.db.count.return_value = 0
                state = get_state()
                self.assertEqual(state["habits"][0]["can_check"], can_check)
                self.assertEqual(state["habits"][0]["waiting_for_time"], not can_check)
                self.assertEqual(state["refresh_after_ms"], delay)

    def test_write_rejects_early_and_accepts_at_scheduled_time(self):
        habit = frappe._dict(
            name="daily", frequency="Daily", daily_time="08:30:00", is_active=1
        )
        with (
            patch("habit_tracker_v2.tracking.get_owned_habit", return_value=habit),
            patch("habit_tracker_v2.tracking.now_datetime") as clock,
            patch("habit_tracker_v2.tracking.frappe") as framework,
        ):
            framework.throw.side_effect = frappe.ValidationError
            framework.db.exists.return_value = False
            clock.return_value = datetime(2026, 12, 2, 8, 29, 59)
            with self.assertRaises(frappe.ValidationError):
                set_check(habit.name, True)
            framework.get_doc.assert_not_called()

            clock.return_value = datetime(2026, 12, 2, 8, 30)
            self.assertEqual(set_check(habit.name, True), {"success": True})
            framework.get_doc.return_value.insert.assert_called_once()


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

        today = getdate(nowdate())
        with patch(
            "habit_tracker_v2.tracking.now_datetime", return_value=datetime.combine(today, time(8, 30))
        ):
            set_check(habit.name, True)
            set_check(habit.name, True)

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

        today = getdate(nowdate())
        with patch(
            "habit_tracker_v2.tracking.now_datetime", return_value=datetime.combine(today, time(8, 30))
        ):
            set_check(habit.name, True)
            set_check(habit.name, False)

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
