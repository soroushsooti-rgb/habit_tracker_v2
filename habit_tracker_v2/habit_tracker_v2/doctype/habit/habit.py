# Copyright (c) 2026, soroush and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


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
    # end: auto-generated types

    _DOCTYPE_NAME = "Habit"

    def validate(self):
        if not self.habit_name:
            frappe.throw("Habit Name is required")

        if self.frequency == "Daily":
            if not self.daily_time:
                frappe.throw("Daily Time is required")

            self.weekly_target = None
            self.monthly_target = None

        elif self.frequency == "Weekly":
            if not self.weekly_target or self.weekly_target < 1:
                frappe.throw("Times Per Week must be at least 1")

            if self.weekly_target > 7:
                frappe.throw("Times Per Week cannot exceed 7")

            self.daily_time = None
            self.monthly_target = None

        elif self.frequency == "Monthly":
            if not self.monthly_target or self.monthly_target < 1:
                frappe.throw("Times Per Month must be at least 1")

            self.daily_time = None
            self.weekly_target = None

        else:
            frappe.throw("Invalid habit frequency")
