"""Syllabus progress: what is done and what is pending, per batch and subject."""

import frappe
from frappe.utils import getdate, today

from bb_schedular.services import progress, tuition
from bb_schedular.utils import hhmm, parse_json, require_staff_or_manager


def _my_pairs(staff: str) -> set[tuple[str, str]]:
	"""(batch, subject) pairs a teacher has in any active plan running today or later."""
	current = frappe.get_all("Weekly Plan", filters={"is_active": 1}, fields=["name", "effective_to"])
	names = [p.name for p in current if not p.effective_to or getdate(p.effective_to) >= getdate(today())]
	if not names:
		return set()
	rows = frappe.get_all(
		"Weekly Plan Slot",
		filters={"parenttype": "Weekly Plan", "parent": ("in", names), "staff": staff},
		fields=["parent", "subject"],
	)
	batch_of = dict(frappe.get_all("Weekly Plan", filters={"name": ("in", names)}, fields=["name", "batch"], as_list=True))
	return {(batch_of[r.parent], r.subject) for r in rows}


def _can_edit(ctx, batch: str, subject: str) -> bool:
	return ctx.manager or bool(ctx.employee and (batch, subject) in _my_pairs(ctx.employee.name))


def _batches(names=None, standard=None) -> list:
	"""BB Academy batches; batches named explicitly are always returned (even with no students now)."""
	rows = tuition.batches(standard)
	if names is None:
		return rows
	known = {b.name: b for b in rows}
	return [known.get(n) or frappe._dict(tuition.batch_info(n), sort_order=0) for n in names]


@frappe.whitelist(methods=["GET"])
def get_overview(scope: str = "mine", standard: str | None = None) -> dict:
	"""Cards of (batch, subject) with lesson / portion counts. scope=all is for managers."""
	ctx = require_staff_or_manager()
	if scope == "all" and ctx.manager:
		batches = _batches(standard=standard)
		pairs = {(b.name, s) for b in batches for s in tuition.subjects_of(b.standard) if tuition.lessons_for(b.standard, s)}
	else:
		pairs = _my_pairs(ctx.employee.name) if ctx.employee else set()
		batches = _batches({b for b, _ in pairs})
	batch_map = {b.name: b for b in batches}

	cards = []
	cache: dict[tuple, list] = {}
	for batch, subject in pairs:
		b = batch_map.get(batch)
		if not b:
			continue
		key = (b.standard, subject)
		if key not in cache:
			cache[key] = progress.lessons_for(b.standard, subject)
		lessons = cache[key]
		rows = progress.progress_rows([batch], [x["id"] for x in lessons])
		states = [progress.lesson_state(x, rows.get((batch, x["id"]))) for x in lessons]
		nxt = next(((x, s) for x, s in zip(lessons, states) if s["status"] != "Completed"), None)
		cards.append(
			{
				"batch": batch,
				"batch_title": b.batch_title,
				"standard": b.standard,
				"gender": b.gender,
				"subject": subject,
				"sort": (b.sort_order or 10**6, b.batch_title, subject),
				"next_lesson": {"lesson_no": nxt[0]["lesson_no"], "title": nxt[0]["title"], "pending": nxt[1]["portions_total"] - nxt[1]["portions_done"]} if nxt else None,
				**progress.summarize(lessons, states),
			}
		)
	cards.sort(key=lambda c: c.pop("sort"))
	return {"cards": cards, "scope": "all" if scope == "all" and ctx.manager else "mine"}


@frappe.whitelist(methods=["GET"])
def get_detail(batch: str, subject: str) -> dict:
	ctx = require_staff_or_manager()
	b = frappe._dict(tuition.batch_info(batch))
	can_edit = _can_edit(ctx, batch, subject)
	if not can_edit and not ctx.manager and not ctx.employee:
		frappe.throw("Not permitted.", frappe.PermissionError)
	lessons = progress.lessons_for(b.standard, subject)
	rows = progress.progress_rows([batch], [x["id"] for x in lessons])
	out = [{**x, **progress.lesson_state(x, rows.get((batch, x["id"])))} for x in lessons]
	recent = frappe.get_all(
		"Class Log",
		filters={"batch": batch, "subject": subject},
		fields=["name", "date", "status", "staff_name", "covered_summary", "remarks", "from_time", "to_time"],
		order_by="date desc, from_time desc",
		limit=15,
	)
	for r in recent:
		r["date"] = str(r["date"])
		r["from_time"] = hhmm(r["from_time"])
		r["to_time"] = hhmm(r["to_time"])
	return {
		"batch": b,
		"subject": subject,
		"can_edit": can_edit,
		"lessons": out,
		"summary": progress.summarize(lessons, out),
		"recent_logs": recent,
	}


@frappe.whitelist(methods=["POST"])
def save_lesson(batch: str, lesson: str, done_portions=None, lesson_completed=None) -> dict:
	ctx = require_staff_or_manager()
	found = progress.lessons_for("", names=[lesson])
	if not found:
		frappe.throw("Lesson not found.", frappe.DoesNotExistError)
	x = found[0]
	if not _can_edit(ctx, batch, x["subject"]):
		frappe.throw("Only the teacher of this subject for this batch can update its progress.", frappe.PermissionError)
	completed = None if lesson_completed is None else bool(frappe.utils.cint(lesson_completed)) if not isinstance(lesson_completed, bool) else lesson_completed
	progress.save_lesson_progress(batch, x, parse_json(done_portions, []), ctx.employee.name if ctx.employee else None, completed)
	row = progress.progress_rows([batch], [lesson]).get((batch, lesson))
	return {**x, **progress.lesson_state(x, row)}
