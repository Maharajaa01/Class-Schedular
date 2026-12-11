# Copyright (c) 2026, Maharaja and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from bb_schedular.services.plans import validate_plan


class WeeklyPlan(Document):
	def validate(self):
		validate_plan(self)
