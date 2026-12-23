"""Install / migrate setup. Safe to run any number of times.

``sync()`` syncs only this app's DocTypes and runs setup, without a full ``bench migrate``:

    bench --site bbacademy-erp.dreamtechsolution.com execute bb_schedular.setup.install.sync
"""

import frappe

from bb_schedular.constants import ROLE_SCHEDULE_MANAGER

APP = "bb_schedular"

# Masters this app used to keep a copy of; they are read from BB Academy now.
REMOVED_DOCTYPES = (
	"School Standard Subject",
	"Syllabus Portion",
	"Syllabus Lesson",
	"School Batch",
	"School Subject",
	"School Standard",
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
	remove_copied_masters()
	create_indexes()


def remove_copied_masters():
	for doctype in REMOVED_DOCTYPES:
		if frappe.db.exists("DocType", doctype) and frappe.db.get_value("DocType", doctype, "module") == "Bb Schedular":
			frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
		if not frappe.db.exists("DocType", doctype) and frappe.db.table_exists(doctype):
			frappe.db.sql_ddl(f"drop table `tab{doctype}`")


def create_indexes():
	for doctype, fields in (
		("Class Log", ["date", "slot"]),
		("Syllabus Progress", ["batch", "lesson"]),
		("Weekly Plan Slot", ["staff", "day"]),
	):
		frappe.db.add_index(doctype, fields)
