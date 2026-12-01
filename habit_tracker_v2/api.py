
import frappe
from frappe.utils import escape_html, validate_email_address


# --------------------------------------------------
# Authentication & Ownership
# --------------------------------------------------

def get_current_user():
    user = frappe.session.user

    if not user or user == "Guest":
        frappe.throw(
            "Authentication required.",
            frappe.AuthenticationError
        )

    return user


def get_owned_habit(habit_name):
    user = get_current_user()

    # Explicit ownership check
    habit = frappe.db.get_value(
        "Habit",
        {
            "name": habit_name,
            "owner": user
        },
        "name"
    )

    if not habit:
        frappe.throw(
            "Habit not found or access denied.",
            frappe.DoesNotExistError
        )

    return frappe.get_doc("Habit", habit)


# --------------------------------------------------
# Registration
# --------------------------------------------------

@frappe.whitelist(allow_guest=True, methods=["POST"])
def register_user(full_name: str, email: str, password: str):
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if not full_name:
        frappe.throw("Full name is required.")

    if not email:
        frappe.throw("Email is required.")

    validate_email_address(email, throw=True)

    if len(password) < 8:
        frappe.throw("Password must contain at least 8 characters.")

    if frappe.db.exists("User", {"email": email}):
        frappe.throw("This email is already registered.")

    if frappe.db.get_single_value("Website Settings", "disable_signup"):
        frappe.throw("Registration is disabled.")

    user = frappe.get_doc({
        "doctype": "User",
        "email": email,
        "first_name": escape_html(full_name),
        "enabled": 1,
        "new_password": password,
        "user_type": "Website User"
    })

    user.flags.ignore_permissions = True
    user.insert()

    return {
        "success": True,
        "message": "Account created successfully.",
        "user": user.name
    }


# --------------------------------------------------
# Get Habits
# --------------------------------------------------

@frappe.whitelist(methods=["GET"])
def get_habits():
    user = get_current_user()

    habits = frappe.get_all(
        "Habit",
        filters={"owner": user},
        fields=[
            "name",
            "habit_name",
            "description",
            "frequency",
            "daily_time",
            "weekly_target",
            "monthly_target",
            "is_active",
            "creation"
        ],
        order_by="creation desc",
        limit_page_length=100
    )

    return habits


# --------------------------------------------------
# Create Habit
# --------------------------------------------------

@frappe.whitelist(methods=["POST"])
def create_habit(
    habit_name: str,
    description: str = "",
    frequency: str = "Daily",
    daily_time: str | None = None,
    weekly_target: int | None = None,
    monthly_target: int | None = None
):
    user = get_current_user()

    habit_name = (habit_name or "").strip()
    description = description or ""
    frequency = (frequency or "").strip()

    if not habit_name:
        frappe.throw("Habit name is required.")

    if len(habit_name) > 140:
        frappe.throw("Habit name is too long.")

    # Validate frequency against DocType options
    frequency_field = frappe.get_meta("Habit").get_field("frequency")

    allowed_frequencies = [
        option.strip()
        for option in (frequency_field.options or "").splitlines()
        if option.strip()
    ]

    if allowed_frequencies and frequency not in allowed_frequencies:
        frappe.throw("Invalid habit frequency.")

    doc = frappe.get_doc({
        "doctype": "Habit",
        "habit_name": habit_name,
        "description": description,
        "frequency": frequency,
        "daily_time": daily_time,
        "weekly_target": weekly_target,
        "monthly_target": monthly_target,
        "is_active": 1,
        "owner": user
    })

    # Ownership is assigned by the server, not trusted from the client.
    doc.insert(ignore_permissions=True)

    return {
        "success": True,
        "habit": doc.as_dict()
    }


# --------------------------------------------------
# Update Habit
# --------------------------------------------------

@frappe.whitelist(methods=["POST"])
def update_habit(habit_name: str, is_active: bool | int | str):
    doc = get_owned_habit(habit_name)

    if str(is_active).lower() not in ("0", "1", "true", "false"):
        frappe.throw("Invalid is_active value.")

    doc.is_active = 1 if str(is_active).lower() in ("1", "true") else 0

    doc.save(ignore_permissions=True)

    return {
        "success": True,
        "habit": doc.as_dict()
    }


# --------------------------------------------------
# Delete Habit
# --------------------------------------------------

@frappe.whitelist(methods=["POST"])
def delete_habit(habit_name: str):
    doc = get_owned_habit(habit_name)

    doc.delete(ignore_permissions=True)

    return {
        "success": True,
        "message": "Habit deleted successfully."
    }
