# Copyright (c) 2026, soroush and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


# On IntegrationTestCase, the doctype test records and all
# link-field test record dependencies are recursively loaded
# Use these module variables to add/remove to/from that list
EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]



class IntegrationTestHabit(IntegrationTestCase):
	"""
	Integration tests for Habit.
	Use this class for testing interactions between multiple components.
	"""


	def test_habit_name_is_required(self):
		habit = frappe.get_doc({
			"doctype": "Habit",
			"frequency": "Daily",
			"is_active": 1
		})

		with self.assertRaises(frappe.ValidationError):
			habit.insert()

