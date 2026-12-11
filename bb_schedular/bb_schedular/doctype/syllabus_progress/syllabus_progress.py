# Copyright (c) 2026, Maharaja and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SyllabusProgress(Document):
	def validate(self):
		clash = frappe.db.get_value("Syllabus Progress", {"batch": self.batch, "lesson": self.lesson, "name": ("!=", self.name)})
		if clash:
			frappe.throw(f"Progress for this lesson and batch already exists ({clash}).")
