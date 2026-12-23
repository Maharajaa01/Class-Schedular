"""End-to-end check of the schedule APIs. Everything is rolled back at the end.

    bench --site <site> execute bb_schedular.tests.flow_check.run

BB Academy is replaced by a small fixed payload (``FAKE``), so the check neither needs the
tuition site nor touches the cached masters. It needs two Active Employees linked to users.
"""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, today

from bb_schedular.services import tuition
from bb_schedular.utils import weekday

STD = "ZZ Test Std"
B1 = f"{STD}|I|Girls"
B2 = f"{STD}|I|Boys"
FAKE = {
	"standards": [{"name": STD, "group": "General", "academic_order": 99, "subjects": ["Maths", "Science"]}],
	"subjects": ["Maths", "Science"],
	"batches": [
		{"name": B1, "standard": STD, "batch_name": "I", "gender": "Girls", "students": 5},
		{"name": B2, "standard": STD, "batch_name": "I", "gender": "Boys", "students": 4},
	],
	"lessons": [
		{"name": "ZZ Algebra", "title": "Algebra", "standard": STD, "subject": "Maths", "order": 2, "portions": ["1M", "2M"]},
		{"name": "ZZ Real Numbers", "title": "Real Numbers", "standard": STD, "subject": "Maths", "order": 1, "portions": ["1M", "2M", "5M"]},
		{"name": "ZZ Geometry", "title": "Geometry", "standard": STD, "subject": "Maths", "order": 0, "portions": []},
		{"name": "ZZ Light", "title": "Light", "standard": STD, "subject": "Science", "order": 1, "portions": ["1M"]},
	],
	"portions": ["1M", "2M", "5M"],
}


def run():
	try:
		with patch.object(tuition, "_raw", return_value=FAKE):
			tuition.refresh()
			_run()
		print("FLOW CHECK PASSED")
	finally:
		frappe.db.rollback()
		frappe.set_user("Administrator")
		if hasattr(frappe.local, "bb_schedular_masters"):
			del frappe.local.bb_schedular_masters


def _expect_error(fn, text):
	try:
		fn()
	except Exception as e:
		assert text.lower() in str(e).lower(), f"expected '{text}', got: {e}"
		frappe.db.rollback(save_point="flow")
		frappe.db.savepoint("flow")
		frappe.clear_messages()
		return
	raise AssertionError(f"expected an error containing '{text}'")


def _run():
	from bb_schedular.api import overview, planner, progress, session, setup, teacher

	frappe.set_user("Administrator")
	emps = frappe.get_all("Employee", filters={"status": "Active", "user_id": ("is", "set")}, fields=["name", "user_id", "employee_name"], limit=2)
	t1, t2 = emps[0], emps[1]

	m = setup.get_masters()
	assert [b.name for b in m["batches"]] == [B1, B2] and m["standards"][0].subjects == ["Maths", "Science"]
	lessons = setup.get_lessons(STD, "Maths")
	# ordered by lesson_order, unordered (0) last; numbered 1..n
	assert [(l["lesson_no"], l["title"]) for l in lessons] == [(1, "Real Numbers"), (2, "Algebra"), (3, "Geometry")], lessons
	l1, l2, l3 = lessons
	assert [p["id"] for p in l1["portions"]] == ["1M", "2M", "5M"] and not l3["portions"]

	day = weekday(today())
	slot = {"day": day, "from_time": "09:00", "to_time": "10:00", "subject": "Maths", "staff": t1.name, "activity": "Test + Class", "lessons": [l1["id"]], "homework": "Write any 10 sums"}
	plan = planner.save_plan(B1, [slot], effective_from=add_days(today(), -7))
	assert plan["slots"][0]["staff_name"] == t1.employee_name
	assert plan["batch_title"] == f"{STD} · Batch I · Girls" and plan["standard"] == STD and plan["gender"] == "Girls"

	frappe.db.savepoint("flow")
	_expect_error(lambda: planner.save_plan(B2, [{**slot, "subject": "History", "staff": None}], effective_from=today()), "not a subject")
	_expect_error(lambda: planner.save_plan(B2, [slot, {**slot, "from_time": "09:30", "to_time": "10:30"}], effective_from=today()), "overlaps")
	_expect_error(lambda: planner.save_plan(B2, [slot], effective_from=today()), "already teaching")
	_expect_error(lambda: planner.save_plan(B1, [], effective_from=today()), "already has an active plan")

	r = planner.copy_plan(plan["name"], [B2], 0)
	assert len(r["copied_to"]) == 1
	board = planner.get_board(STD)
	assert len(board["batches"]) == 2 and all(b["plan"] for b in board["batches"])

	# teacher view
	frappe.set_user(t1.user_id)
	boot = session.get_boot()
	assert boot["employee"]["name"] == t1.name and boot["has_access"]
	d = teacher.get_day()
	mine = [s for s in d["slots"] if s["batch"] == B1]
	assert len(mine) == 1, d
	s = mine[0]
	assert s["planned_lessons"][0]["portions_total"] == 3
	assert s["subject_progress"]["lessons_total"] == 3 and s["subject_progress"]["portions_pending"] == 3 + 2 + 1

	teacher.save_log(today(), s["id"], "Partially Completed", [{"lesson": l1["id"], "portions": ["1M"]}], "ok")
	det = progress.get_detail(B1, "Maths")
	assert det["can_edit"] and det["lessons"][0]["status"] == "In Progress" and det["summary"]["portions_done"] == 1
	assert frappe.db.get_value("Syllabus Progress", {"batch": B1, "lesson": l1["id"]}, "subject") == "Maths"
	teacher.save_log(today(), s["id"], "Completed", [{"lesson": l1["id"], "portions": ["1M", "2M", "5M"]}, {"lesson": l3["id"], "portions": [], "lesson_completed": True}], "")
	assert frappe.db.count("Class Log", {"slot": s["id"], "date": today()}) == 1
	det = progress.get_detail(B1, "Maths")
	assert det["summary"]["lessons_completed"] == 2 and det["summary"]["lessons_pending"] == 1, det["summary"]

	progress.save_lesson(B1, l1["id"], ["1M"])
	assert progress.get_detail(B1, "Maths")["lessons"][0]["status"] == "In Progress"

	ov = progress.get_overview("mine")
	assert any(c["batch"] == B1 and c["subject"] == "Maths" for c in ov["cards"]), ov
	wk = teacher.get_week()
	assert sum(len(x["slots"]) for x in wk["days"]) >= 1

	frappe.db.savepoint("flow")
	_expect_error(lambda: teacher.save_log(add_days(today(), 1), s["id"], "Completed"), "today or earlier")
	_expect_error(lambda: setup.refresh_masters(), "Schedule Manager")
	_expect_error(lambda: overview.get_day(), "Schedule Manager")

	frappe.set_user(t2.user_id)
	if not frappe.db.get_value("Has Role", {"parent": t2.user_id, "role": ("in", ["Schedule Manager", "System Manager"])}):
		_expect_error(lambda: teacher.save_log(today(), s["id"], "Completed"), "assigned teacher")
		_expect_error(lambda: teacher.get_day(staff=t1.name), "own schedule")

	frappe.set_user("Administrator")
	o = overview.get_day(standard=STD)
	assert o["counts"]["total"] == 2 and o["counts"]["Completed"] == 1, o["counts"]
	assert len(progress.get_overview("all", STD)["cards"]) == 4
	nv = planner.start_new_version(plan["name"], add_days(today(), 3))
	assert len(planner.get_plan(B1)["history"]) == 2 and nv["slots"]
	print("checked with", t1.employee_name, "and", t2.employee_name)
