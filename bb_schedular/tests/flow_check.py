"""End-to-end smoke check of the schedule APIs. Everything is rolled back at the end.

    bench --site <site> execute bb_schedular.tests.flow_check.run
"""

import frappe
from frappe.utils import add_days, getdate, today

from bb_schedular.utils import weekday


def run():
	try:
		_run()
		print("FLOW CHECK PASSED")
	finally:
		frappe.db.rollback()
		frappe.set_user("Administrator")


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

	std = setup.save_standard("ZZ Test Std", 99)
	b1 = setup.save_batch(std, "Batch 1", "Girls")
	b2 = setup.save_batch(std, "Batch 1", "Boys")
	assert frappe.db.get_value("School Batch", b1, "batch_title") == "ZZ Test Std · Batch 1 · Girls"
	if not frappe.db.exists("School Subject", "Maths"):
		setup.save_subject("Maths", "MAT", "pink")

	lessons = setup.bulk_add_lessons(std, "Maths", "1. Real Numbers | Ex 1.1, Ex 1.2\n2. Algebra | Ex 2.1\nGeometry")
	assert [l["lesson_no"] for l in lessons] == [1, 2, 3], lessons
	l1, l2, l3 = lessons
	assert len(l1["portions"]) == 2 and not l3["portions"]
	# editing keeps portion ids
	edited = setup.save_lesson(std, "Maths", 1, "Real Numbers", [{"id": l1["portions"][0]["id"], "title": "Exercise 1.1"}, {"id": l1["portions"][1]["id"], "title": "Ex 1.2"}, {"title": "Example sums"}], name=l1["id"])
	assert edited["portions"][0]["id"] == l1["portions"][0]["id"] and len(edited["portions"]) == 3
	l1 = edited

	day = weekday(today())
	slot = {"day": day, "from_time": "09:00", "to_time": "10:00", "subject": "Maths", "staff": t1.name, "activity": "Test + Class", "lessons": [l1["id"]], "homework": "Write any 10 sums", "test_portion": "Chp 1, 5"}
	plan = planner.save_plan(b1, [slot], effective_from=add_days(today(), -7))
	assert plan["slots"][0]["staff_name"] == t1.employee_name

	frappe.db.savepoint("flow")
	# batch overlap inside a plan
	_expect_error(lambda: planner.save_plan(b2, [slot, {**slot, "from_time": "09:30", "to_time": "10:30"}], effective_from=today()), "overlaps")
	# staff clash across batches
	_expect_error(lambda: planner.save_plan(b2, [slot], effective_from=today()), "already teaching")
	# second active plan for the same batch
	_expect_error(lambda: planner.save_plan(b1, [], effective_from=today()), "already has an active plan")

	# copy without staff works
	r = planner.copy_plan(plan["name"], [b2], 0)
	assert len(r["copied_to"]) == 1
	board = planner.get_board(std)
	assert len(board["batches"]) == 2 and all(b["plan"] for b in board["batches"])

	# teacher view
	frappe.set_user(t1.user_id)
	boot = session.get_boot()
	assert boot["employee"]["name"] == t1.name and boot["has_access"]
	d = teacher.get_day()
	mine = [s for s in d["slots"] if s["batch"] == b1]
	assert len(mine) == 1, d
	s = mine[0]
	assert s["planned_lessons"][0]["portions_total"] == 3
	assert s["subject_progress"]["lessons_total"] == 3 and s["subject_progress"]["portions_pending"] == 3 + 1 + 1

	teacher.save_log(today(), s["id"], "Partially Completed", [{"lesson": l1["id"], "portions": [l1["portions"][0]["id"]]}], "ok")
	det = progress.get_detail(b1, "Maths")
	assert det["can_edit"] and det["lessons"][0]["status"] == "In Progress" and det["summary"]["portions_done"] == 1
	# re-marking the same class updates the log, never duplicates it
	teacher.save_log(today(), s["id"], "Completed", [{"lesson": l1["id"], "portions": [p["id"] for p in l1["portions"]]}, {"lesson": l3["id"], "portions": [], "lesson_completed": True}], "")
	assert frappe.db.count("Class Log", {"slot": s["id"], "date": today()}) == 1
	det = progress.get_detail(b1, "Maths")
	assert det["summary"]["lessons_completed"] == 2 and det["summary"]["lessons_pending"] == 1, det["summary"]
	assert det["summary"]["portions_pending"] == 1

	# undo a portion on the progress screen
	progress.save_lesson(b1, l1["id"], [l1["portions"][0]["id"]])
	assert progress.get_detail(b1, "Maths")["lessons"][0]["status"] == "In Progress"

	ov = progress.get_overview("mine")
	assert any(c["batch"] == b1 and c["subject"] == "Maths" for c in ov["cards"]), ov
	wk = teacher.get_week()
	assert sum(len(x["slots"]) for x in wk["days"]) >= 1

	frappe.db.savepoint("flow")
	_expect_error(lambda: teacher.save_log(add_days(today(), 1), s["id"], "Completed"), "today or earlier")
	_expect_error(lambda: setup.save_standard("Nope"), "Schedule Manager")
	_expect_error(lambda: overview.get_day(), "Schedule Manager")

	# another teacher cannot mark it or see the first teacher's day
	frappe.set_user(t2.user_id)
	if not frappe.db.get_value("Has Role", {"parent": t2.user_id, "role": ("in", ["Schedule Manager", "System Manager"])}):
		_expect_error(lambda: teacher.save_log(today(), s["id"], "Completed"), "assigned teacher")
		_expect_error(lambda: teacher.get_day(staff=t1.name), "own schedule")

	frappe.set_user("Administrator")
	o = overview.get_day(standard=std)
	assert o["counts"]["total"] == 2 and o["counts"]["Completed"] == 1, o["counts"]
	print("checked with", t1.employee_name, "and", t2.employee_name)
