"""End-to-end smoke test of every API, run inside one transaction that is rolled back.

    bench --site <site> execute bb_schedular.tests.smoke.run

Nothing it creates is kept. It needs two Active Employees linked to users.
"""

import json

import frappe
from frappe.utils import add_days, today

from bb_schedular.api import overview, planner, progress, session, setup, teacher
from bb_schedular.utils import weekday


def _expect_error(fn, *args, contains="", **kwargs):
	try:
		fn(*args, **kwargs)
	except Exception as e:
		frappe.local.message_log = []
		assert contains.lower() in str(e).lower(), f"unexpected error: {e}"
		return str(e)
	raise AssertionError(f"{fn.__name__} should have failed")


def run():
	try:
		_run()
		print("SMOKE TEST PASSED")
	finally:
		frappe.set_user("Administrator")
		frappe.db.rollback()
		print("rolled back")


def _run():
	frappe.set_user("Administrator")
	emps = frappe.get_all("Employee", filters={"status": "Active", "user_id": ("is", "set")}, fields=["name", "employee_name", "user_id"], limit=2, order_by="creation asc")
	assert len(emps) == 2
	e1, e2 = emps
	day = weekday(today())

	std = setup.save_standard("ZZ Test Std", 99)
	girls = setup.save_batch(std, "Batch 1", "Girls")
	boys = setup.save_batch(std, "Batch 1", "Boys")
	_expect_error(setup.save_batch, std, "Batch 1", "Girls", contains="already exists")
	print("batches", girls, boys, frappe.db.get_value("School Batch", girls, "batch_title"))

	lessons = setup.bulk_add_lessons(std, "Maths", "1. Relations | Ex 1.1, Ex 1.2, Example sums\n2. Squareroot, Matrices | Ex 3.15, Graph\nCh 5 Geometry")
	assert [x["lesson_no"] for x in lessons] == [1, 2, 5], lessons
	assert len(lessons[0]["portions"]) == 3
	l1, l2, l5 = lessons
	setup.bulk_add_lessons(std, "Science", "Light | Ln 1 to 11, Ln 12 to 17")
	_expect_error(setup.bulk_add_lessons, std, "Maths", "2. Dup", contains="already exists")

	# edit a lesson keeping portion ids
	edited = setup.save_lesson(std, "Maths", 1, "Relations & Functions", json.dumps([{"id": l1["portions"][0]["id"], "title": "Ex 1.1 (all)"}, {"title": "Ex 1.3"}]), name=l1["id"])
	assert edited["portions"][0]["id"] == l1["portions"][0]["id"] and len(edited["portions"]) == 2
	l1 = edited

	slot_m = {"day": day, "from_time": "09:00", "to_time": "10:00", "subject": "Maths", "staff": e1.name, "activity": "Test + Class", "lessons": [l1["id"], l2["id"]], "test_portion": "Chp. 1, 5 (5 Marks)", "homework": "Write any 10 sums"}
	slot_s = {"day": day, "from_time": "10:00", "to_time": "11:00", "subject": "Science", "staff": e2.name, "activity": "1M Study + Test", "homework": "Ln 1 to 11", "completed_portion": "Ln 12 to 17", "excellent_portion": "Ln 18 to 23", "test": "Ln 1 to 23"}
	_expect_error(planner.save_plan, girls, json.dumps([slot_m, {**slot_s, "from_time": "09:30"}]), contains="overlaps")
	plan = planner.save_plan(girls, json.dumps([slot_m, slot_s]), effective_from=add_days(today(), -7))
	assert len(plan["slots"]) == 2
	slot_ids = [s["id"] for s in plan["slots"]]
	# re-save keeps row ids (class logs point at them)
	plan = planner.save_plan(girls, json.dumps(plan["slots"]), effective_from=plan["effective_from"], plan=plan["name"])
	assert [s["id"] for s in plan["slots"]] == slot_ids
	_expect_error(planner.save_plan, girls, json.dumps([slot_m]), effective_from=today(), contains="already has an active plan")

	# staff clash across batches
	_expect_error(planner.save_plan, boys, json.dumps([slot_m]), effective_from=today(), contains="already teaching")
	r = planner.copy_plan(plan["name"], json.dumps([boys]), 0)
	assert r["copied_to"], r
	board = planner.get_board(std)
	assert len(board["batches"]) == 2 and all(b["plan"] for b in board["batches"])
	assert planner.get_plan(boys)["plan"]["slots"][0]["staff"] is None

	# ---- as teacher e1
	frappe.set_user(e1.user_id)
	boot = session.get_boot()
	assert boot["employee"]["name"] == e1.name and boot["has_access"], boot
	d = teacher.get_day()
	mine = [s for s in d["slots"] if s["batch"] == girls]
	assert len(mine) == 1 and mine[0]["subject"] == "Maths", d
	s = mine[0]
	assert s["subject_progress"]["lessons_total"] == 3 and s["subject_progress"]["portions_total"] == 2 + 2 + 1, s["subject_progress"]
	assert [x["id"] for x in s["planned_lessons"]] == [l1["id"], l2["id"]]
	_expect_error(teacher.save_log, today(), slot_ids[1], "Completed", contains="assigned teacher")
	_expect_error(teacher.save_log, add_days(today(), 1), s["id"], "Completed", contains="today or earlier")
	teacher.save_log(today(), s["id"], "Partially Completed", json.dumps([{"lesson": l1["id"], "portions": [l1["portions"][0]["id"]]}, {"lesson": l5["id"], "portions": [], "lesson_completed": True}]), "3 absent")
	# second save updates the same log, adds portions
	log = teacher.save_log(today(), s["id"], "Completed", json.dumps([{"lesson": l1["id"], "portions": [p["id"] for p in l1["portions"]]}]), "done")
	assert frappe.db.count("Class Log", {"slot": s["id"], "date": today()}) == 1
	d = teacher.get_day()
	s = next(x for x in d["slots"] if x["batch"] == girls)
	assert s["log"]["status"] == "Completed"
	assert s["planned_lessons"][0]["status"] == "Completed", s["planned_lessons"][0]
	sp = s["subject_progress"]
	assert sp["lessons_completed"] == 2 and sp["portions_pending"] == 2, sp
	print("subject progress after logging", sp)

	ov = progress.get_overview("mine")
	assert any(c["batch"] == girls and c["subject"] == "Maths" for c in ov["cards"]), ov
	det = progress.get_detail(girls, "Maths")
	assert det["can_edit"] and det["summary"]["lessons_pending"] == 1 and det["recent_logs"]
	# undo one portion from the progress screen
	row = progress.save_lesson(girls, l1["id"], json.dumps([l1["portions"][0]["id"]]))
	assert row["status"] == "In Progress"
	_expect_error(progress.save_lesson, girls, frappe.get_all("Syllabus Lesson", {"standard": std, "subject": "Science"}, pluck="name")[0], "[]", contains="only the teacher")
	wk = teacher.get_week()
	assert sum(len(x["slots"]) for x in wk["days"]) >= 1
	_expect_error(overview.get_day, contains="")
	_expect_error(setup.save_standard, "X", contains="Schedule Manager")
	_expect_error(teacher.get_day, staff=e2.name, contains="your own")

	# ---- manager again
	frappe.set_user("Administrator")
	o = overview.get_day(standard=std)
	assert o["counts"]["total"] == 4 and o["counts"]["Completed"] == 1 and o["counts"]["Unassigned"] == 2, o["counts"]
	assert len(progress.get_overview("all", std)["cards"]) == 4
	nv = planner.start_new_version(plan["name"], add_days(today(), 3))
	assert planner.get_plan(girls)["plan"]["name"] == plan["name"]  # old one still runs today
	assert len(planner.get_plan(girls)["history"]) == 2 and nv["slots"]
	_expect_error(setup.delete_master, "Syllabus Lesson", l1["id"], contains="")
	print("all checks ok")
