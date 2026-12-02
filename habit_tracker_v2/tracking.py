
import calendar
import json
from datetime import datetime, time, timedelta
from hashlib import sha256

import frappe
from frappe.utils import get_time, now_datetime

from habit_tracker_v2.api import get_current_user, get_habits, get_owned_habit


WEEK_DAYS = {
    5: "Saturday",
    6: "Sunday",
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
}


def parse_days(value):
    if not value:
        return []

    if isinstance(value, list):
        return value

    try:
        result = json.loads(value)
    except (TypeError, ValueError):
        return []

    return result if isinstance(result, list) else []


def period_start(frequency, today):
    if frequency == "Weekly":
        # Keep the existing Monday-based weekly period.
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


def is_scheduled_today(habit, today):
    if habit.frequency == "Daily":
        return True

    if habit.frequency == "Weekly":
        selected_days = parse_days(habit.weekly_days)
        today_name = WEEK_DAYS[today.weekday()]
        return today_name in selected_days

    if habit.frequency == "Monthly":
        selected_days = parse_days(habit.monthly_days)
        return today.day in selected_days

    return False


def daily_check_start(habit, today):
    if habit.frequency != "Daily" or habit.daily_time in (None, ""):
        return None

    return datetime.combine(today, get_time(habit.daily_time))


def get_target(habit):
    if habit.frequency == "Weekly":
        return len(parse_days(habit.weekly_days))

    if habit.frequency == "Monthly":
        return len(parse_days(habit.monthly_days))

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
    now = now_datetime()
    today = now.date()
    next_refresh = datetime.combine(today + timedelta(days=1), time.min)
    habits = get_habits()

    for habit in habits:
        start = period_start(habit.frequency, today)
        end = period_end(habit.frequency, today)
        target = get_target(habit)

        # Convert stored JSON strings into arrays for Nuxt.
        habit["weekly_days"] = parse_days(habit.get("weekly_days"))
        habit["monthly_days"] = parse_days(habit.get("monthly_days"))

        today_key = sha256(
            f"{habit['name']}:{today}".encode()
        ).hexdigest()

        habit["checked"] = bool(
            frappe.db.exists("Habit Completion", today_key)
        )

        check_start = daily_check_start(habit, today)
        habit["waiting_for_time"] = check_start is not None and now < check_start
        habit["daily_time"] = check_start.time().isoformat() if check_start is not None else None

        habit["can_check"] = bool(
            habit["is_active"]
            and is_scheduled_today(habit, today)
            and not habit["waiting_for_time"]
        )

        if habit["is_active"] and habit["waiting_for_time"]:
            next_refresh = min(next_refresh, check_start)

        habit["completed_count"] = get_completion_count(
            frappe.get_doc("Habit", habit["name"]),
            today,
        )

        habit["target_count"] = target
        habit["period_start"] = start
        habit["period_end"] = end
        habit["progress"] = (
            min(100, int(habit["completed_count"] * 100 / target))
            if target > 0 else 0
        )

    return {
        "user": user,
        "habits": habits,
        "date": today.isoformat(),
        "refresh_after_ms": max(0, int((next_refresh - now_datetime()).total_seconds() * 1000)),
    }


@frappe.whitelist(methods=["POST"])
def set_check(habit_name: str, checked: bool):
    habit = get_owned_habit(habit_name)
    now = now_datetime()
    today = now.date()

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

        if not is_scheduled_today(habit, today):
            frappe.throw(
                "This habit cannot be completed today because today "
                "is not one of its scheduled days."
            )

        check_start = daily_check_start(habit, today)
        if check_start is not None and now < check_start:
            frappe.throw("This habit can only be completed after its scheduled time.")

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
