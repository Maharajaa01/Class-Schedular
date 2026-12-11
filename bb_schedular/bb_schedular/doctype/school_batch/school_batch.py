# Copyright (c) 2026, Maharaja and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SchoolBatch(Document):
	def validate(self):
		self.batch_name = (self.batch_name or "").strip()
		self.batch_title = f"{self.standard} · {self.batch_name} · {self.gender}"
		clash = frappe.db.get_value(
			"School Batch",
			{"standard": self.standard, "batch_name": self.batch_name, "gender": self.gender, "name": ("!=", self.name)},
		)
		if clash:
			frappe.throw(f"{self.batch_title} already exists ({clash}).")
