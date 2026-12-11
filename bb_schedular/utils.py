"""Helpers shared by the API and services. Dates and times are site-local (Asia/Kolkata)."""

from datetime import timedelta

import frappe
from frappe.utils import get_time, getdate

from bb_schedular.constants import MANAGER_ROLES, WEEKDAYS


class Ctx(frappe._dict):
	"""Who is calling: user, linked Active Employee (or None) and whether they manage schedules."""


def employee_for_user(user: str | None = None):
	"""The Active Employee linked to ``user`` (oldest wins, same rule as the other BB apps)."""
	user = user or frappe.session.user
	if not user or user in ("Guest", "Administrator"):
		return None
	rows = frappe.get_all(
		"Employee",
		filters={"user_id": user, "status": "Active"},
		fields=["name", "employee_name", "image", "department", "designation", "gender"],
		order_by="creation asc",
		limit=1,
		ignore_permissions=True,
	)
	return rows[0] if rows else None


def is_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & set(MANAGER_ROLES))


def require_login() -> Ctx:
	if frappe.session.user == "Guest":
		raise frappe.AuthenticationError("Login to access")
	return Ctx(user=frappe.session.user, employee=employee_for_user(), manager=is_manager())


def require_manager() -> Ctx:
	ctx = require_login()
	if not ctx.manager:
		frappe.throw("Only a Schedule Manager can change the schedule setup.", frappe.PermissionError)
	return ctx


def require_staff_or_manager() -> Ctx:
	ctx = require_login()
	if not ctx.employee and not ctx.manager:
		frappe.throw("Your login is not linked to an active Employee record.", frappe.PermissionError)
	return ctx


def weekday(date) -> str:
	return WEEKDAYS[getdate(date).weekday()]


def hhmm(value) -> str:
	"""Time / timedelta / str -> "HH:MM" ("" when empty)."""
	if value in (None, ""):
		return ""
	if isinstance(value, timedelta):
		total = int(value.total_seconds())
		return f"{total // 3600:02d}:{total % 3600 // 60:02d}"
	t = get_time(value)
	return f"{t.hour:02d}:{t.minute:02d}"


def minutes(value) -> int:
	text = hhmm(value)
	if not text:
		return 0
	h, m = text.split(":")
	return int(h) * 60 + int(m)


def split_ids(value) -> list[str]:
	return [x.strip() for x in (value or "").split(",") if x.strip()]


def parse_json(value, default):
	if value in (None, ""):
		return default
	if isinstance(value, (list, dict)):
		return value
	try:
		return frappe.parse_json(value)
	except Exception:
		return default
