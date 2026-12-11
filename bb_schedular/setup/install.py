"""Install / migrate setup. Safe to run any number of times.

``sync()`` syncs only this app's DocTypes and runs setup, without a full ``bench migrate``:

    bench --site bbacademy-erp.dreamtechsolution.com execute bb_schedular.setup.install.sync
"""

import frappe

from bb_schedular.constants import ROLE_SCHEDULE_MANAGER

APP = "bb_schedular"

DEFAULT_SUBJECTS = (
	("Tamil", "TAM", "violet"),
	("English", "ENG", "teal"),
	("Maths", "MAT", "pink"),
	("Science", "SCI", "sky"),
	("Social", "SOC", "lime"),
)


def after_install():
	setup()


def after_migrate():
	setup()


def sync():
	from frappe.model.sync import sync_for

	sync_for(APP, force=False, reset_permissions=False)
	setup()
	frappe.db.commit()
	print("bb_schedular: schema synced and setup complete")


def setup():
	if not frappe.db.exists("Role", ROLE_SCHEDULE_MANAGER):
		frappe.get_doc({"doctype": "Role", "role_name": ROLE_SCHEDULE_MANAGER, "desk_access": 1}).insert(ignore_permissions=True)
	for i, (name, short, color) in enumerate(DEFAULT_SUBJECTS, 1):
		if not frappe.db.exists("School Subject", name):
			frappe.get_doc(
				{"doctype": "School Subject", "subject_name": name, "short_name": short, "color": color, "sort_order": i}
			).insert(ignore_permissions=True)
	create_indexes()


def create_indexes():
	for doctype, fields in (
		("Class Log", ["date", "slot"]),
		("Syllabus Progress", ["batch", "lesson"]),
		("Weekly Plan Slot", ["staff", "day"]),
		("Syllabus Lesson", ["standard", "subject"]),
	):
		frappe.db.add_index(doctype, fields)
