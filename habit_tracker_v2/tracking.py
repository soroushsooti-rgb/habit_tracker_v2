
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


def get_target(habit):
    if habit.frequency == "Daily":
        return 1

    if habit.frequency == "Weekly":
        return habit.weekly_target or 1

    if habit.frequency == "Monthly":
        return habit.monthly_target or 1

    return 1


def get_period_end(frequency, start):
    if frequency == "Weekly":
        return start + timedelta(days=6)

    if frequency == "Monthly":
        if start.month == 12:
            return start.replace(
                year=start.year + 1,
                month=1,
                day=1
            ) - timedelta(days=1)

        return start.replace(
            month=start.month + 1,
            day=1
        ) - timedelta(days=1)

    return start


def get_completion_count(habit, start, end):
    return frappe.db.count(
        "Habit Completion",
        {
            "habit": habit.name,
            "completed_on": ["between", [start, end]]
        }
    )


@frappe.whitelist(methods=["GET"])
def get_state():
    user = get_current_user()
    today = getdate(nowdate())
    habits = get_habits()

    for habit in habits:
        start = period_start(habit.frequency, today)
        end = get_period_end(habit.frequency, start)

        completed_count = get_completion_count(
            habit,
            start,
            end
        )

        target = get_target(habit)

        today_key = sha256(
            f"{habit.name}:{today}".encode()
        ).hexdigest()

        habit.checked = frappe.db.exists(
            "Habit Completion",
            today_key
        ) is not None

        habit.completed_count = completed_count
        habit.target_count = target
        habit.period_start = start
        habit.period_end = end
        habit.progress = min(
            completed_count / target,
            1
        )

    return {
        "user": user,
        "habits": habits,
        "date": today.isoformat()
    }


@frappe.whitelist(methods=["POST"])
def set_check(habit_name: str, checked: bool):
    habit = get_owned_habit(habit_name)

    today = getdate(nowdate())

    key = sha256(
        f"{habit.name}:{today}".encode()
    ).hexdigest()

    if str(checked).lower() in ("1", "true"):
        if not habit.is_active:
            frappe.throw("Activate the habit before checking it.")

        if not frappe.db.exists("Habit Completion", key):
            frappe.get_doc({
                "doctype": "Habit Completion",
                "completion_key": key,
                "habit": habit.name,
                "period_start": period_start(
                    habit.frequency,
                    today
                ),
                "completed_on": today,
            }).insert(ignore_permissions=True)

    else:
        frappe.db.delete(
            "Habit Completion",
            {
                "name": key,
                "owner": habit.owner
            }
        )

    return {
        "success": True
    }


@frappe.whitelist(methods=["POST"])
def delete_habit(habit_name: str):
    habit = get_owned_habit(habit_name)

    frappe.db.delete(
        "Habit Completion",
        {"habit": habit.name}
    )

    habit.delete(ignore_permissions=True)

    return {
        "success": True
    }
