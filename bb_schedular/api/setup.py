"""Masters for the Schedule app, all read live from BB Academy (see services.tuition).

Standards, subjects, batches, lessons and portions are edited on the tuition site only.
"""

import frappe

from bb_schedular.constants import GENDERS, SUBJECT_COLORS
from bb_schedular.services import progress, tuition
from bb_schedular.utils import require_manager, require_staff_or_manager


@frappe.whitelist(methods=["GET"])
def get_masters() -> dict:
	"""Readable by every staff member (pickers and filters)."""
	ctx = require_staff_or_manager()
	data = {
		"standards": tuition.standards(),
		"subjects": tuition.subjects(),
		"batches": tuition.batches(),
		"genders": list(GENDERS),
		"colors": list(SUBJECT_COLORS),
	}
	if ctx.manager:
		data["staff"] = frappe.get_all(
			"Employee",
			filters={"status": "Active"},
			fields=["name", "employee_name", "designation", "department", "user_id", "gender"],
			order_by="employee_name asc",
		)
	return data


@frappe.whitelist(methods=["POST"])
def refresh_masters() -> dict:
	"""Read BB Academy again now instead of waiting for the cache to expire."""
	require_manager()
	tuition.refresh()
	return get_masters()


@frappe.whitelist(methods=["GET"])
def get_lessons(standard: str, subject: str) -> list[dict]:
	require_staff_or_manager()
	return progress.lessons_for(standard, subject)
