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

