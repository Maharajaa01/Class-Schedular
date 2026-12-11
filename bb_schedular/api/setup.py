"""Masters for the Schedule Manager: standards, subjects, batches, staff and the syllabus."""

import re

import frappe
from frappe.utils import cint

from bb_schedular.constants import GENDERS, SUBJECT_COLORS
from bb_schedular.services import progress
from bb_schedular.utils import parse_json, require_manager, require_staff_or_manager


@frappe.whitelist(methods=["GET"])
def get_masters() -> dict:
	"""Readable by every staff member (pickers and filters); only managers may change them."""
	ctx = require_staff_or_manager()
	data = {
		"standards": frappe.get_all(
			"School Standard", fields=["name", "standard_name", "sort_order", "is_active"], order_by="sort_order asc, name asc"
		),
		"subjects": frappe.get_all(
			"School Subject", fields=["name", "subject_name", "short_name", "color", "sort_order", "is_active"], order_by="sort_order asc, name asc"
		),
		"batches": frappe.get_all(
			"School Batch",
			fields=["name", "batch_title", "standard", "batch_name", "gender", "sort_order", "is_active"],
			order_by="standard asc, sort_order asc, batch_name asc",
		),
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


def _upsert(doctype: str, name: str | None, values: dict):
	doc = frappe.get_doc(doctype, name) if name else frappe.new_doc(doctype)
	doc.update(values)
	doc.save(ignore_permissions=True)
	return doc


@frappe.whitelist(methods=["POST"])
def save_standard(standard_name: str, sort_order=0, is_active=1, name: str | None = None) -> str:
	require_manager()
	standard_name = (standard_name or "").strip()
	if not standard_name:
		frappe.throw("Enter the standard, e.g. 10th Std.")
	if name and name != standard_name:
		frappe.rename_doc("School Standard", name, standard_name, force=True)
		name = standard_name
	return _upsert("School Standard", name, {"standard_name": standard_name, "sort_order": cint(sort_order), "is_active": cint(is_active)}).name


@frappe.whitelist(methods=["POST"])
def save_subject(subject_name: str, short_name: str = "", color: str = "indigo", sort_order=0, is_active=1, name: str | None = None) -> str:
	require_manager()
	subject_name = (subject_name or "").strip()
	if not subject_name:
		frappe.throw("Enter the subject name.")
	if color not in SUBJECT_COLORS:
		color = "indigo"
	if name and name != subject_name:
		frappe.rename_doc("School Subject", name, subject_name, force=True)
		name = subject_name
	return _upsert(
		"School Subject",
		name,
		{"subject_name": subject_name, "short_name": (short_name or "").strip(), "color": color, "sort_order": cint(sort_order), "is_active": cint(is_active)},
	).name


@frappe.whitelist(methods=["POST"])
def save_batch(standard: str, batch_name: str, gender: str, sort_order=0, is_active=1, name: str | None = None) -> str:
	require_manager()
	if gender not in GENDERS:
		frappe.throw("Choose Girls, Boys or Mixed.")
	return _upsert(
		"School Batch",
		name,
		{"standard": standard, "batch_name": batch_name, "gender": gender, "sort_order": cint(sort_order), "is_active": cint(is_active)},
	).name


@frappe.whitelist(methods=["POST"])
def delete_master(doctype: str, name: str) -> None:
	require_manager()
	if doctype not in ("School Standard", "School Subject", "School Batch", "Syllabus Lesson"):
		frappe.throw("Not allowed.", frappe.PermissionError)
	try:
		frappe.delete_doc(doctype, name, ignore_permissions=True)
	except frappe.LinkExistsError:
		frappe.throw(f"{name} is already used in plans or progress. Mark it inactive instead of deleting it.")


# ------------------------------------------------------------------ syllabus
@frappe.whitelist(methods=["GET"])
def get_lessons(standard: str, subject: str) -> list[dict]:
	require_staff_or_manager()
	return progress.lessons_for(standard, subject)


@frappe.whitelist(methods=["POST"])
def save_lesson(standard: str, subject: str, lesson_no, title: str, portions=None, planned_periods=0, name: str | None = None) -> dict:
	"""``portions`` is [{id?, title}]; existing ids are kept so batch progress on them survives edits."""
	require_manager()
	doc = frappe.get_doc("Syllabus Lesson", name) if name else frappe.new_doc("Syllabus Lesson")
	doc.update(
		{
			"standard": standard,
			"subject": subject,
			"lesson_no": cint(lesson_no),
			"lesson_title": (title or "").strip(),
			"planned_periods": cint(planned_periods),
		}
	)
	existing = {r.name for r in doc.portions}
	rows = []
	for p in parse_json(portions, []):
		text = (p.get("title") or "").strip()
		if not text:
			continue
		row = {"portion_title": text}
		if p.get("id") in existing:
			row["name"] = p["id"]
		rows.append(row)
	doc.set("portions", rows)
	doc.save(ignore_permissions=True)
	return progress.lessons_for("", names=[doc.name])[0]


LINE = re.compile(r"^\s*(?:(?:L(?:esson)?|Ch(?:apter|p)?)\.?\s*)?(\d+)\s*[.):\-]?\s+(.*)$", re.I)


@frappe.whitelist(methods=["POST"])
def bulk_add_lessons(standard: str, subject: str, text: str) -> list[dict]:
	"""One lesson per line: "3. Algebra | Ex 3.1, Ex 3.2, Example sums".

	The number is optional (next free number is used); portions go after "|" separated by commas.
	"""
	require_manager()
	used = {
		cint(x)
		for x in frappe.get_all("Syllabus Lesson", filters={"standard": standard, "subject": subject}, pluck="lesson_no")
	}
	next_no = max(used, default=0) + 1
	created = 0
	for raw in (text or "").splitlines():
		if not raw.strip():
			continue
		head, _, tail = raw.partition("|")
		m = LINE.match(head)
		if m:
			no, title = cint(m.group(1)), m.group(2).strip()
		else:
			no, title = next_no, head.strip()
		if not title:
			continue
		if no in used:
			frappe.throw(f"Lesson {no} already exists for {subject}. Edit it instead, or remove that line.")
		portions = [{"title": p.strip()} for p in re.split(r"[,;]", tail) if p.strip()]
		save_lesson(standard, subject, no, title, portions)
		used.add(no)
		next_no = max(used) + 1
		created += 1
	if not created:
		frappe.throw("Nothing to add. Write one lesson per line.")
	return progress.lessons_for(standard, subject)
