
# Copyright (c) 2026, soroush and contributors
# For license information, please see license.txt

import json

import frappe
from frappe.model.document import Document


WEEK_DAYS = {
    "Saturday",
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
}


class Habit(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        description: DF.SmallText | None
        frequency: DF.Literal["Daily", "Weekly", "Monthly"]
        habit_name: DF.Data | None
        is_active: DF.Check
        daily_time: DF.Time | None
        weekly_days: DF.SmallText | None
        monthly_days: DF.SmallText | None

    # end: auto-generated types

    _DOCTYPE_NAME = "Habit"

    def validate(self):
        if not self.habit_name:
            frappe.throw("Habit Name is required")

        if self.frequency == "Daily":
            if self.daily_time in (None, ""):
                frappe.throw("Daily Time is required")

            self.weekly_days = None
            self.monthly_days = None
            self.weekly_target = None
            self.monthly_target = None

        elif self.frequency == "Weekly":
            selected_days = self.parse_json_list(
                self.weekly_days,
                "Weekly Days"
            )

            if not selected_days:
                frappe.throw("Select at least one day of the week.")

            invalid_days = [
                day for day in selected_days
                if not isinstance(day, str) or day not in WEEK_DAYS
            ]

            if invalid_days:
                frappe.throw("One or more selected weekdays are invalid.")

            # Remove duplicate days and keep a consistent order.
            ordered_days = [
                day for day in [
                    "Saturday",
                    "Sunday",
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday",
                ]
                if day in selected_days
            ]

            self.weekly_days = json.dumps(ordered_days)

            self.daily_time = None
            self.monthly_days = None
            self.weekly_target = None
            self.monthly_target = None

        elif self.frequency == "Monthly":
            selected_days = self.parse_json_list(
                self.monthly_days,
                "Monthly Days"
            )

            if not selected_days:
                frappe.throw("Select at least one day of the month.")

            invalid_days = [
                day for day in selected_days
                if type(day) is not int or day < 1 or day > 31
            ]

            if invalid_days:
                frappe.throw(
                    "Monthly days must be numbers between 1 and 31."
                )

            ordered_days = sorted(set(selected_days))

            self.monthly_days = json.dumps(ordered_days)

            self.daily_time = None
            self.weekly_days = None
            self.weekly_target = None
            self.monthly_target = None

        else:
            frappe.throw("Invalid habit frequency")

    @staticmethod
    def parse_json_list(value, field_label):
        if not value:
            return []

        try:
            result = json.loads(value)
        except (TypeError, ValueError):
            frappe.throw(f"{field_label} must contain valid JSON.")

        if not isinstance(result, list):
            frappe.throw(f"{field_label} must be a list.")

        return result
