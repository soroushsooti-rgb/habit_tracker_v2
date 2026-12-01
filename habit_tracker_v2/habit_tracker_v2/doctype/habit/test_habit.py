
# Copyright (c) 2026, soroush and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


EXTRA_TEST_RECORD_DEPENDENCIES = []
IGNORE_TEST_RECORD_DEPENDENCIES = []


class IntegrationTestHabit(IntegrationTestCase):

    def test_habit_name_is_required(self):
        habit = frappe.get_doc({
            "doctype": "Habit",
            "frequency": "Daily",
            "is_active": 1
        })

        with self.assertRaises(frappe.ValidationError):
            habit.insert()

    def test_daily_habit_requires_time(self):
        habit = frappe.get_doc({
            "doctype": "Habit",
            "habit_name": "Daily Test",
            "frequency": "Daily"
        })

        with self.assertRaises(frappe.ValidationError):
            habit.validate()

    def test_daily_habit_accepts_time(self):
        habit = frappe.get_doc({
            "doctype": "Habit",
            "habit_name": "Daily Test",
            "frequency": "Daily",
            "daily_time": "08:30:00"
        })

        habit.validate()

        self.assertEqual(str(habit.daily_time), "08:30:00")

    def test_weekly_habit_rejects_more_than_seven(self):
        habit = frappe.get_doc({
            "doctype": "Habit",
            "habit_name": "Weekly Test",
            "frequency": "Weekly",
            "weekly_target": 8
        })

        with self.assertRaises(frappe.ValidationError):
            habit.validate()

    def test_monthly_habit_requires_target(self):
        habit = frappe.get_doc({
            "doctype": "Habit",
            "habit_name": "Monthly Test",
            "frequency": "Monthly"
        })

        with self.assertRaises(frappe.ValidationError):
            habit.validate()
