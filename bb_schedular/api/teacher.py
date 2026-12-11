"""A teacher's day and week, and marking a class as taken."""

import frappe
from frappe.utils import add_days, getdate, today

from bb_schedular.constants import LogStatus
from bb_schedular.services import plans, progress
from bb_schedular.utils import hhmm, parse_json, require_staff_or_manager, weekday


def _staff_for(ctx, staff: str | None) -> str | None:
	if staff and staff != (ctx.employee or {}).get("name"):
		if not ctx.manager:
			frappe.throw("You can only see your own schedule.", frappe.PermissionError)
		return staff
	return ctx.employee.name if ctx.employee else None


def _logs(date, slot_ids) -> dict:
	if not slot_ids:
		return {}
	rows = frappe.get_all(
		"Class Log",
		filters={"date": date, "slot": ("in", list(slot_ids))},
		fields=["name", "slot", "status", "covered", "covered_summary", "remarks", "modified"],
	)
	return {
		r.slot: {
			"name": r.name,
			"status": r.status,
			"covered": parse_json(r.covered, []),
			"summary": r.covered_summary or "",
			"remarks": r.remarks or "",
		}
		for r in rows
	}


@frappe.whitelist(methods=["GET"])
def get_day(date: str | None = None, staff: str | None = None) -> dict:
	ctx = require_staff_or_manager()
	date = getdate(date or today())
	staff = _staff_for(ctx, staff)
	slots = plans.slots_on(date, staff=staff) if staff else []
	logs = _logs(date, [s["id"] for s in slots])

	# planned lessons, with this batch's progress on each
	lesson_ids = {lid for s in slots for lid in s["lessons"]}
	lessons = {x["id"]: x for x in progress.lessons_for("", names=lesson_ids)}
	rows = progress.progress_rows({s["batch"] for s in slots}, list(lessons)) if slots else {}

	# subject totals for each (batch, subject) on the day
	pairs = {(s["batch"], s["standard"], s["subject"]) for s in slots}
	totals = {}
	for batch, standard, subject in pairs:
		all_lessons = progress.lessons_for(standard, subject)
		prog = progress.progress_rows([batch], [x["id"] for x in all_lessons])
		states = [progress.lesson_state(x, prog.get((batch, x["id"]))) for x in all_lessons]
		totals[(batch, subject)] = progress.summarize(all_lessons, states)

	for s in slots:
		s["log"] = logs.get(s["id"])
		s["planned_lessons"] = [
			{**lessons[lid], **progress.lesson_state(lessons[lid], rows.get((s["batch"], lid)))}
			for lid in s["lessons"]
			if lid in lessons
		]
		s["subject_progress"] = totals.get((s["batch"], s["subject"]))

	return {
		"date": str(date),
		"weekday": weekday(date),
		"is_today": date == getdate(today()),
		"staff": staff,
		"slots": slots,
	}


@frappe.whitelist(methods=["GET"])
def get_week(start: str | None = None, staff: str | None = None) -> dict:
	"""Seven days from the Monday of ``start``'s week."""
	ctx = require_staff_or_manager()
	staff = _staff_for(ctx, staff)
	d = getdate(start or today())
	monday = add_days(d, -d.weekday())
	days = []
	for i in range(7):
		date = getdate(add_days(monday, i))
		slots = plans.slots_on(date, staff=staff) if staff else []
		logs = _logs(date, [s["id"] for s in slots])
		for s in slots:
			log = logs.get(s["id"])
			s["log_status"] = log["status"] if log else None
		days.append({"date": str(date), "weekday": weekday(date), "slots": slots})
	return {"start": str(monday), "staff": staff, "days": days}


@frappe.whitelist(methods=["POST"])
def save_log(date: str, slot: str, status: str, covered=None, remarks: str | None = None) -> dict:
	ctx = require_staff_or_manager()
	date = getdate(date)
	if date > getdate(today()):
		frappe.throw("You can only mark classes for today or earlier.")
	if status not in LogStatus.ALL:
		frappe.throw("Choose Completed, Partially Completed or Not Taken.")

	row = frappe.db.get_value(
		"Weekly Plan Slot", {"name": slot, "parenttype": "Weekly Plan"}, plans.SLOT_FIELDS, as_dict=True
	)
	if not row:
		frappe.throw("This class is no longer in the weekly plan.", frappe.DoesNotExistError)
	plan = next((p for p in plans.active_plans_on(date) if p.name == row.parent), None)
	if not plan or row.day != weekday(date):
		frappe.throw(f"This class is not scheduled on {weekday(date)} {date}.")
	my_staff = ctx.employee.name if ctx.employee else None
	if row.staff != my_staff and not ctx.manager:
		frappe.throw("Only the assigned teacher can mark this class.", frappe.PermissionError)

	covered = [
		{"lesson": c.get("lesson"), "portions": list(c.get("portions") or []), "lesson_completed": bool(c.get("lesson_completed"))}
		for c in parse_json(covered, [])
		if isinstance(c, dict) and c.get("lesson")
	]
	if status == LogStatus.NOT_TAKEN:
		covered = []

	name = frappe.db.get_value("Class Log", {"date": date, "slot": slot})
	doc = frappe.get_doc("Class Log", name) if name else frappe.new_doc("Class Log")
	doc.update(
		{
			"date": date,
			"slot": slot,
			"weekly_plan": row.parent,
			"batch": plan.batch,
			"subject": row.subject,
			"staff": row.staff or my_staff,
			"from_time": hhmm(row.from_time),
			"to_time": hhmm(row.to_time),
			"status": status,
			"covered": frappe.as_json(covered),
			"covered_summary": progress.describe(covered),
			"remarks": (remarks or "").strip(),
		}
	)
	doc.save(ignore_permissions=True)
	if covered:
		progress.add_coverage(plan.batch, covered, my_staff)
	return {"name": doc.name, "status": doc.status}
