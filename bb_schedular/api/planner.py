"""Weekly plans: the Mon-Sun timetable and study plan for each batch."""

import frappe
from frappe.utils import cint, getdate, today

from bb_schedular.constants import WEEKDAYS
from bb_schedular.services import plans, progress, tuition
from bb_schedular.utils import hhmm, parse_json, require_manager, require_staff_or_manager, split_ids

SLOT_INPUT = (
	"day",
	"from_time",
	"to_time",
	"subject",
	"staff",
	"activity",
	"test_portion",
	"homework",
	"completed_portion",
	"excellent_portion",
	"test",
	"remarks",
)


def _plan_dict(doc) -> dict:
	return {
		"name": doc.name,
		"batch": doc.batch,
		"batch_title": doc.batch_title,
		"standard": doc.standard,
		"gender": doc.gender,
		"effective_from": str(doc.effective_from) if doc.effective_from else None,
		"effective_to": str(doc.effective_to) if doc.effective_to else None,
		"is_active": doc.is_active,
		"notes": doc.notes or "",
		"slots": sorted(
			[plans.slot_dict(s, doc) for s in doc.slots],
			key=lambda s: (WEEKDAYS.index(s["day"]), s["from_time"]),
		),
	}


def current_plan_name(batch: str, on=None) -> str | None:
	"""The plan in force on ``on`` (today), else the next one to start, else the latest one."""
	on = getdate(on or today())
	rows = frappe.get_all(
		"Weekly Plan",
		filters={"batch": batch},
		fields=["name", "effective_from", "effective_to", "is_active"],
		order_by="effective_from desc, creation desc",
	)
	for r in rows:
		if r.is_active and getdate(r.effective_from) <= on and (not r.effective_to or getdate(r.effective_to) >= on):
			return r.name
	future = [r for r in rows if r.is_active and getdate(r.effective_from) > on]
	if future:
		return future[-1].name
	return rows[0].name if rows else None


def _with_planned(batches: list, standard: str) -> list:
	"""BB Academy's batches plus any batch that still has an active plan but no students now."""
	known = {b.name for b in batches}
	extra = frappe.get_all("Weekly Plan", filters={"standard": standard, "is_active": 1}, pluck="batch", distinct=True)
	return [*batches, *(frappe._dict(tuition.batch_info(x)) for x in extra if x not in known)]


@frappe.whitelist(methods=["GET"])
def get_board(standard: str, date: str | None = None) -> dict:
	"""Every batch of a standard with its current plan: the familiar printed weekly chart."""
	require_staff_or_manager()
	batches = _with_planned(tuition.batches(standard), standard)
	out = []
	for b in batches:
		name = current_plan_name(b.name, date)
		out.append({**b, "plan": _plan_dict(frappe.get_doc("Weekly Plan", name)) if name else None})
	return {"standard": standard, "days": list(WEEKDAYS), "batches": out}


@frappe.whitelist(methods=["GET"])
def get_plan(batch: str, plan: str | None = None) -> dict:
	require_staff_or_manager()
	b = frappe._dict(tuition.batch_info(batch))
	name = plan or current_plan_name(batch)
	history = frappe.get_all(
		"Weekly Plan",
		filters={"batch": batch},
		fields=["name", "effective_from", "effective_to", "is_active"],
		order_by="effective_from desc",
	)
	for h in history:
		h["effective_from"] = str(h["effective_from"])
		h["effective_to"] = str(h["effective_to"]) if h["effective_to"] else None
	return {
		"batch": b,
		"plan": _plan_dict(frappe.get_doc("Weekly Plan", name)) if name else None,
		"history": history,
		"lessons": progress.lessons_for(b.standard),
	}


def _apply_slots(doc, slots, keep_staff=True):
	existing = {s.name for s in doc.slots}
	rows = []
	for s in slots:
		row = {k: (s.get(k) or None) for k in SLOT_INPUT}
		if not keep_staff:
			row["staff"] = None
		row["from_time"] = hhmm(row["from_time"]) or None
		row["to_time"] = hhmm(row["to_time"]) or None
		row["lessons"] = ",".join(s.get("lessons") or []) if isinstance(s.get("lessons"), list) else ",".join(split_ids(s.get("lessons")))
		row["staff_name"] = frappe.db.get_value("Employee", row["staff"], "employee_name") if row["staff"] else None
		if s.get("id") in existing:
			row["name"] = s["id"]
		rows.append(row)
	doc.set("slots", rows)


@frappe.whitelist(methods=["POST"])
def save_plan(batch: str, slots=None, effective_from: str | None = None, effective_to: str | None = None, notes: str = "", is_active=1, plan: str | None = None) -> dict:
	require_manager()
	doc = frappe.get_doc("Weekly Plan", plan) if plan else frappe.new_doc("Weekly Plan")
	if plan and doc.batch != batch:
		frappe.throw("This plan belongs to another batch.")
	doc.batch = batch
	doc.effective_from = effective_from or doc.effective_from or today()
	doc.effective_to = effective_to or None
	doc.is_active = cint(is_active)
	doc.notes = notes
	_apply_slots(doc, parse_json(slots, []))
	doc.save(ignore_permissions=True)
	return _plan_dict(doc)


@frappe.whitelist(methods=["POST"])
def copy_plan(plan: str, batches=None, include_staff=0) -> dict:
	"""Copy a plan's slots into other batches' current plans (or new plans from the same date)."""
	require_manager()
	src = frappe.get_doc("Weekly Plan", plan)
	slots = [plans.slot_dict(s, src) for s in src.slots]
	for s in slots:
		s.pop("id", None)
	done = []
	for batch in parse_json(batches, []):
		if batch == src.batch:
			continue
		name = current_plan_name(batch)
		doc = frappe.get_doc("Weekly Plan", name) if name else frappe.new_doc("Weekly Plan")
		if not name:
			doc.batch = batch
			doc.effective_from = src.effective_from
			doc.effective_to = src.effective_to
			doc.is_active = 1
		_apply_slots(doc, slots, keep_staff=bool(cint(include_staff)))
		doc.save(ignore_permissions=True)
		done.append(doc.batch_title or batch)
	return {"copied_to": done}


@frappe.whitelist(methods=["POST"])
def start_new_version(plan: str, effective_from: str) -> dict:
	"""End ``plan`` the day before ``effective_from`` and start a copy from that date (for a new term)."""
	require_manager()
	src = frappe.get_doc("Weekly Plan", plan)
	start = getdate(effective_from)
	if start <= getdate(src.effective_from):
		frappe.throw("The new version must start after the current one started.")
	src.effective_to = frappe.utils.add_days(start, -1)
	src.save(ignore_permissions=True)
	new = frappe.new_doc("Weekly Plan")
	new.batch = src.batch
	new.effective_from = start
	new.is_active = 1
	new.notes = src.notes
	slots = [plans.slot_dict(s, src) for s in src.slots]
	for s in slots:
		s.pop("id", None)
	_apply_slots(new, slots)
	new.save(ignore_permissions=True)
	return _plan_dict(new)
