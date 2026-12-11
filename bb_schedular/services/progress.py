"""Syllabus progress per batch.

One Syllabus Progress row per (batch, lesson) holds the IDs of the lesson's portions that are done.
A lesson with portions is Completed when all of them are done; a lesson without portions is
marked Completed as a whole. "Pending" counts always come from these rows and the current syllabus,
so adding a portion to a lesson later simply makes it pending again for every batch.
"""

import frappe
from frappe.utils import today

from bb_schedular.constants import LessonStatus
from bb_schedular.utils import parse_json


def lessons_for(standard: str, subject: str | None = None, names=None) -> list[dict]:
	filters = {}
	if names is not None:
		if not names:
			return []
		filters["name"] = ("in", list(names))
	else:
		filters["standard"] = standard
		if subject:
			filters["subject"] = subject
	lessons = frappe.get_all(
		"Syllabus Lesson",
		filters=filters,
		fields=["name", "standard", "subject", "lesson_no", "lesson_title", "planned_periods"],
		order_by="subject asc, lesson_no asc",
	)
	if not lessons:
		return []
	portions = frappe.get_all(
		"Syllabus Portion",
		filters={"parenttype": "Syllabus Lesson", "parent": ("in", [x.name for x in lessons])},
		fields=["name", "parent", "portion_title", "idx"],
		order_by="idx asc",
	)
	by_lesson: dict[str, list] = {}
	for p in portions:
		by_lesson.setdefault(p.parent, []).append({"id": p.name, "title": p.portion_title})
	return [
		{
			"id": x.name,
			"standard": x.standard,
			"subject": x.subject,
			"lesson_no": x.lesson_no,
			"title": x.lesson_title,
			"planned_periods": x.planned_periods or 0,
			"portions": by_lesson.get(x.name, []),
		}
		for x in lessons
	]


def progress_rows(batches, lesson_ids=None) -> dict[tuple, frappe._dict]:
	filters = {"batch": ("in", list(batches))}
	if lesson_ids is not None:
		if not lesson_ids:
			return {}
		filters["lesson"] = ("in", list(lesson_ids))
	rows = frappe.get_all(
		"Syllabus Progress",
		filters=filters,
		fields=["name", "batch", "lesson", "status", "completed_portions", "completed_on"],
	)
	return {(r.batch, r.lesson): r for r in rows}


def lesson_state(lesson: dict, row) -> dict:
	"""Done/pending numbers for one lesson in one batch."""
	valid = {p["id"] for p in lesson["portions"]}
	done = [x for x in parse_json(row.completed_portions if row else None, []) if x in valid]
	total = len(valid)
	if total:
		status = (
			LessonStatus.COMPLETED
			if len(done) == total
			else LessonStatus.IN_PROGRESS
			if done
			else LessonStatus.NOT_STARTED
		)
	else:
		status = (row.status if row else None) or LessonStatus.NOT_STARTED
	return {
		"status": status,
		"done_portions": done,
		"portions_total": total,
		"portions_done": len(done),
		"completed_on": str(row.completed_on) if row and row.completed_on and status == LessonStatus.COMPLETED else None,
	}


def summarize(lessons: list[dict], states: list[dict]) -> dict:
	completed = sum(1 for s in states if s["status"] == LessonStatus.COMPLETED)
	in_progress = sum(1 for s in states if s["status"] == LessonStatus.IN_PROGRESS)
	portions_total = sum(max(s["portions_total"], 1) for s in states)
	portions_done = sum(
		s["portions_done"] if s["portions_total"] else (1 if s["status"] == LessonStatus.COMPLETED else 0) for s in states
	)
	return {
		"lessons_total": len(lessons),
		"lessons_completed": completed,
		"lessons_in_progress": in_progress,
		"lessons_pending": len(lessons) - completed,
		"portions_total": portions_total,
		"portions_done": portions_done,
		"portions_pending": portions_total - portions_done,
		"percent": round(portions_done * 100 / portions_total) if portions_total else 0,
	}


def save_lesson_progress(batch: str, lesson: dict, done_ids, staff: str | None, lesson_completed: bool | None = None):
	"""Store exactly ``done_ids`` (filtered to the lesson's portions) as the lesson's done portions."""
	valid = [p["id"] for p in lesson["portions"]]
	done = [p for p in valid if p in set(done_ids or [])]
	if valid:
		status = (
			LessonStatus.COMPLETED
			if len(done) == len(valid)
			else LessonStatus.IN_PROGRESS
			if done
			else LessonStatus.NOT_STARTED
		)
	elif lesson_completed is None:
		status = (frappe.db.get_value("Syllabus Progress", {"batch": batch, "lesson": lesson["id"]}, "status")) or LessonStatus.NOT_STARTED
	else:
		status = LessonStatus.COMPLETED if lesson_completed else LessonStatus.NOT_STARTED

	name = frappe.db.get_value("Syllabus Progress", {"batch": batch, "lesson": lesson["id"]})
	doc = frappe.get_doc("Syllabus Progress", name) if name else frappe.new_doc("Syllabus Progress")
	if not name:
		doc.batch = batch
		doc.lesson = lesson["id"]
	was_completed = doc.status == LessonStatus.COMPLETED
	doc.completed_portions = frappe.as_json(done)
	doc.status = status
	if status == LessonStatus.COMPLETED and not (was_completed and doc.completed_on):
		doc.completed_on = today()
	elif status != LessonStatus.COMPLETED:
		doc.completed_on = None
	if staff:
		doc.updated_by_staff = staff
	doc.save(ignore_permissions=True)
	return doc


def add_coverage(batch: str, covered: list[dict], staff: str | None):
	"""A class log only ever adds portions; untick them on the Progress screen to undo."""
	ids = [c.get("lesson") for c in covered if c.get("lesson")]
	lessons = {x["id"]: x for x in lessons_for("", names=ids)}
	existing = progress_rows([batch], list(lessons))
	for c in covered:
		lesson = lessons.get(c.get("lesson"))
		if not lesson:
			continue
		row = existing.get((batch, lesson["id"]))
		already = parse_json(row.completed_portions if row else None, [])
		new = list(dict.fromkeys([*already, *(c.get("portions") or [])]))
		lesson_completed = bool(c.get("lesson_completed")) or bool(row and row.status == LessonStatus.COMPLETED)
		if not lesson["portions"]:
			if lesson_completed:
				save_lesson_progress(batch, lesson, [], staff, True)
			elif not row:
				# a lesson without portions that was only taught in part: record it as started
				doc = save_lesson_progress(batch, lesson, [], staff, False)
				doc.db_set("status", LessonStatus.IN_PROGRESS)
			continue
		save_lesson_progress(batch, lesson, new, staff, lesson_completed)


def describe(covered: list[dict]) -> str:
	ids = [c.get("lesson") for c in covered if c.get("lesson")]
	lessons = {x["id"]: x for x in lessons_for("", names=ids)}
	parts = []
	for c in covered:
		lesson = lessons.get(c.get("lesson"))
		if not lesson:
			continue
		titles = {p["id"]: p["title"] for p in lesson["portions"]}
		names = [titles[p] for p in c.get("portions") or [] if p in titles]
		label = f"{lesson['subject']} L{lesson['lesson_no']} {lesson['title']}"
		parts.append(f"{label}: {', '.join(names)}" if names else label)
	return "\n".join(parts)
