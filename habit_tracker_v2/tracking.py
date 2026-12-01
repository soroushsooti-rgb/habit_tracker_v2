
from datetime import timedelta
from hashlib import sha256
import calendar

import frappe
from frappe.utils import getdate, nowdate

from habit_tracker_v2.api import get_current_user, get_habits, get_owned_habit


def period_start(frequency, today):
    if frequency == "Weekly":
        return today - timedelta(days=today.weekday())

    if frequency == "Monthly":
        return today.replace(day=1)

    return today


def period_end(frequency, today):
    if frequency == "Weekly":
        return period_start(frequency, today) + timedelta(days=6)

    if frequency == "Monthly":
        last_day = calendar.monthrange(today.year, today.month)[1]
        return today.replace(day=last_day)

    return today


def get_target(habit):
    if habit.frequency == "Weekly":
        return int(habit.weekly_target or 1)

    if habit.frequency == "Monthly":
        return int(habit.monthly_target or 1)

    return 1


def get_completion_count(habit, today):
    start = period_start(habit.frequency, today)
    end = period_end(habit.frequency, today)

    return frappe.db.count(
        "Habit Completion",
        filters={
            "habit": habit.name,
            "completed_on": ["between", [start, end]],
        },
    )


@frappe.whitelist(methods=["GET"])
def get_state():
    user = get_current_user()
    today = getdate(nowdate())
    habits = get_habits()

    for habit in habits:
        start = period_start(habit.frequency, today)
        end = period_end(habit.frequency, today)
        target = get_target(habit)

        today_key = sha256(
            f"{habit.name}:{today}".encode()
        ).hexdigest()

        habit.checked = bool(
            frappe.db.exists("Habit Completion", today_key)
        )

        habit.completed_count = get_completion_count(habit, today)
        habit.target_count = target
        habit.period_start = start
        habit.period_end = end
        habit.progress = min(
            100,
            int(habit.completed_count * 100 / target),
        )

    return {
        "user": user,
        "habits": habits,
        "date": today.isoformat(),
    }


@frappe.whitelist(methods=["POST"])
def set_check(habit_name: str, checked: bool):
    habit = get_owned_habit(habit_name)
    today = getdate(nowdate())

    checked_value = str(checked).lower()

    if checked_value not in ("1", "0", "true", "false"):
        frappe.throw("Invalid completion value.")

    should_check = checked_value in ("1", "true")

    key = sha256(
        f"{habit.name}:{today}".encode()
    ).hexdigest()

    if should_check:
        if not habit.is_active:
            frappe.throw("Activate the habit before checking it.")

        if not frappe.db.exists("Habit Completion", key):
            frappe.get_doc({
                "doctype": "Habit Completion",
                "completion_key": key,
                "habit": habit.name,
                "period_start": period_start(habit.frequency, today),
                "completed_on": today,
            }).insert(
                ignore_permissions=True,
                ignore_if_duplicate=True,
            )

    else:
        frappe.db.delete(
            "Habit Completion",
            {
                "name": key,
                "owner": habit.owner,
            },
        )

    return {"success": True}


@frappe.whitelist(methods=["POST"])
def delete_habit(habit_name: str):
    habit = get_owned_habit(habit_name)

    frappe.db.delete(
        "Habit Completion",
        {"habit": habit.name},
    )

    habit.delete(ignore_permissions=True)

    return {"success": True}
