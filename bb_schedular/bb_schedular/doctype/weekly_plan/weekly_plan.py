# Copyright (c) 2026, Maharaja and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from bb_schedular.services.plans import validate_plan
from bb_schedular.services.tuition import batch_info


class WeeklyPlan(Document):
	def validate(self):
		info = batch_info(self.batch)
		self.standard, self.gender, self.batch_title = info["standard"], info["gender"], info["batch_title"]
		validate_plan(self)
