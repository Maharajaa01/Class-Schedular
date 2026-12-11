"""Boot data for the /schedule app: who the user is and what they may do."""

import frappe
from frappe.utils import today

from bb_schedular.utils import require_login, weekday


@frappe.whitelist(methods=["GET"])
def get_boot() -> dict:
	ctx = require_login()
	emp = ctx.employee
	return {
		"user": ctx.user,
		"full_name": frappe.utils.get_fullname(ctx.user),
		"has_access": bool(emp) or ctx.manager,
		"employee": dict(emp) if emp else None,
		"manager": ctx.manager,
		"today": today(),
		"weekday": weekday(today()),
	}
