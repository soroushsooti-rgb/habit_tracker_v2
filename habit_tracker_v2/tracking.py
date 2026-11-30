from datetime import timedelta
from hashlib import sha256

import frappe
from frappe.utils import getdate, nowdate

from habit_tracker_v2.api import get_current_user, get_habits, get_owned_habit


def period_start(frequency, today):
    if frequency == "Weekly":
        return today - timedelta(days=today.weekday())
    if frequency == "Monthly":
        return today.replace(day=1)
    return today


@frappe.whitelist(methods=["GET"])
def get_state():
    user = get_current_user()
    today = getdate(nowdate())
    habits = get_habits()
    checks = set()
    if habits:
        starts = {period_start(habit.frequency, today) for habit in habits}
        checks = {
            (check.habit, getdate(check.period_start))
            for check in frappe.get_all(
                "Habit Completion",
                filters={
                    "owner": user,
                    "habit": ["in", [habit.name for habit in habits]],
                    "period_start": ["in", list(starts)],
                },
                fields=["habit", "period_start"],
            )
        }
    for habit in habits:
        habit.checked = (habit.name, period_start(habit.frequency, today)) in checks
    return {"user": user, "habits": habits, "date": today.isoformat()}


@frappe.whitelist(methods=["POST"])
def set_check(habit_name: str, checked: bool):
    habit = get_owned_habit(habit_name)
    today = getdate(nowdate())
    start = period_start(habit.frequency, today)
    key = sha256(f"{habit.name}:{start}".encode()).hexdigest()
    if checked:
        if not habit.is_active:
            frappe.throw("Activate the habit before checking it.")
        frappe.get_doc({
            "doctype": "Habit Completion",
            "completion_key": key,
            "habit": habit.name,
            "period_start": start,
            "completed_on": today,
        }).insert(ignore_permissions=True, ignore_if_duplicate=True)
    else:
        frappe.db.delete("Habit Completion", {"name": key, "owner": habit.owner})
    return {"success": True}


@frappe.whitelist(methods=["POST"])
def delete_habit(habit_name: str):
    habit = get_owned_habit(habit_name)
    frappe.db.delete("Habit Completion", {"habit": habit.name})
    habit.delete(ignore_permissions=True)
    return {"success": True}
