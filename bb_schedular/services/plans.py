"""Weekly plans: validation and "which slots run on this date".

A Weekly Plan belongs to one batch and repeats every week between effective_from and effective_to
(open-ended when empty). Only one active plan may cover a batch on any date, and a staff member
may not be in two places at once across active plans.
"""

import frappe
from frappe.utils import getdate

from bb_schedular.constants import WEEKDAYS
from bb_schedular.services import tuition
from bb_schedular.utils import hhmm, minutes, split_ids, weekday

FAR_FUTURE = getdate("2999-12-31")


def _ranges_overlap(a_from, a_to, b_from, b_to) -> bool:
	return getdate(a_from) <= getdate(b_to or FAR_FUTURE) and getdate(b_from) <= getdate(a_to or FAR_FUTURE)


def validate_plan(doc):
	if doc.effective_to and getdate(doc.effective_to) < getdate(doc.effective_from):
		frappe.throw("Effective To cannot be before Effective From.")

	taught = set(tuition.subjects_of(doc.standard))
	for i, slot in enumerate(doc.slots, 1):
		if taught and slot.subject not in taught:
			frappe.throw(f"Row {i}: {slot.subject} is not a subject of {doc.standard} in BB Academy.")
		if slot.day not in WEEKDAYS:
			frappe.throw(f"Row {i}: choose a day.")
		if minutes(slot.from_time) >= minutes(slot.to_time):
			frappe.throw(f"Row {i} ({slot.day}): the end time must be after the start time.")
		for field in ("activity", "test_portion", "homework", "completed_portion", "excellent_portion", "test", "remarks"):
			slot.set(field, (slot.get(field) or "").strip())
		slot.lessons = ",".join(dict.fromkeys(split_ids(slot.lessons)))
		if slot.staff and not slot.staff_name:
			slot.staff_name = frappe.db.get_value("Employee", slot.staff, "employee_name")

	# the same batch cannot be double-booked inside this plan
	by_day: dict[str, list] = {}
	for slot in doc.slots:
		by_day.setdefault(slot.day, []).append(slot)
	for day, slots in by_day.items():
		slots.sort(key=lambda s: minutes(s.from_time))
		for a, b in zip(slots, slots[1:]):
			if minutes(b.from_time) < minutes(a.to_time):
				frappe.throw(
					f"{day}: {a.subject} ({hhmm(a.from_time)}-{hhmm(a.to_time)}) overlaps "
					f"{b.subject} ({hhmm(b.from_time)}-{hhmm(b.to_time)})."
				)

	if not doc.is_active:
		return

	others = frappe.get_all(
		"Weekly Plan",
		filters={"is_active": 1, "name": ("!=", doc.name or "")},
		fields=["name", "batch", "batch_title", "effective_from", "effective_to"],
	)
	others = [p for p in others if _ranges_overlap(doc.effective_from, doc.effective_to, p.effective_from, p.effective_to)]

	same_batch = [p for p in others if p.batch == doc.batch]
	if same_batch:
		frappe.throw(
			f"{same_batch[0].batch_title or doc.batch} already has an active plan ({same_batch[0].name}) for these dates. "
			"Edit that plan, or set its Effective To date first."
		)

	_check_staff_clashes(doc, others)


def _check_staff_clashes(doc, others):
	mine = [s for s in doc.slots if s.staff]
	if not mine or not others:
		return
	rows = frappe.get_all(
		"Weekly Plan Slot",
		filters={"parenttype": "Weekly Plan", "parent": ("in", [p.name for p in others]), "staff": ("in", list({s.staff for s in mine}))},
		fields=["parent", "day", "from_time", "to_time", "staff", "staff_name", "subject"],
	)
	titles = {p.name: p.batch_title or p.batch for p in others}
	for s in mine:
		for r in rows:
			if r.staff == s.staff and r.day == s.day and minutes(s.from_time) < minutes(r.to_time) and minutes(r.from_time) < minutes(s.to_time):
				frappe.throw(
					f"{s.staff_name or s.staff} is already teaching {r.subject} to {titles[r.parent]} on {s.day} "
					f"{hhmm(r.from_time)}-{hhmm(r.to_time)}."
				)


def active_plans_on(date, batches=None) -> list:
	date = getdate(date)
	filters = {"is_active": 1, "effective_from": ("<=", date)}
	if batches:
		filters["batch"] = ("in", list(batches))
	plans = frappe.get_all(
		"Weekly Plan",
		filters=filters,
		fields=["name", "batch", "batch_title", "standard", "gender", "effective_from", "effective_to"],
	)
	return [p for p in plans if not p.effective_to or getdate(p.effective_to) >= date]


SLOT_FIELDS = [
	"name",
	"parent",
	"idx",
	"day",
	"from_time",
	"to_time",
	"subject",
	"staff",
	"staff_name",
	"activity",
	"lessons",
	"test_portion",
	"homework",
	"completed_portion",
	"excellent_portion",
	"test",
	"remarks",
]


def slots_on(date, staff: str | None = None, batches=None) -> list[dict]:
	"""Every slot that runs on ``date`` (optionally one staff member's), earliest first, with its batch."""
	plans = {p.name: p for p in active_plans_on(date, batches)}
	if not plans:
		return []
	filters = {"parenttype": "Weekly Plan", "parent": ("in", list(plans)), "day": weekday(date)}
	if staff:
		filters["staff"] = staff
	rows = frappe.get_all("Weekly Plan Slot", filters=filters, fields=SLOT_FIELDS)
	out = []
	for r in rows:
		p = plans[r.parent]
		out.append(slot_dict(r, p))
	out.sort(key=lambda s: (s["from_time"], s["batch_title"]))
	return out


def slot_dict(r, plan) -> dict:
	return {
		"id": r.name,
		"plan": r.parent,
		"day": r.day,
		"from_time": hhmm(r.from_time),
		"to_time": hhmm(r.to_time),
		"subject": r.subject,
		"staff": r.staff,
		"staff_name": r.staff_name,
		"activity": r.activity or "",
		"lessons": split_ids(r.lessons),
		"test_portion": r.test_portion or "",
		"homework": r.homework or "",
		"completed_portion": r.completed_portion or "",
		"excellent_portion": r.excellent_portion or "",
		"test": r.test or "",
		"remarks": r.remarks or "",
		"batch": plan.batch,
		"batch_title": plan.batch_title,
		"standard": plan.standard,
		"gender": plan.gender,
	}
