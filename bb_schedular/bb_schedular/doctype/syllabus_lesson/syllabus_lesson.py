# Copyright (c) 2026, Maharaja and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SyllabusLesson(Document):
	def validate(self):
		self.lesson_title = (self.lesson_title or "").strip()
		clash = frappe.db.get_value(
			"Syllabus Lesson",
			{"standard": self.standard, "subject": self.subject, "lesson_no": self.lesson_no, "name": ("!=", self.name)},
		)
		if clash:
			frappe.throw(f"Lesson {self.lesson_no} of {self.subject} ({self.standard}) already exists ({clash}).")
