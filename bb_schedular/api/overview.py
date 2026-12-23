"""Manager's view of a whole day: every class, who takes it and whether it was marked."""

import frappe
from frappe.utils import getdate, today

from bb_schedular.services import plans, tuition
from bb_schedular.utils import require_manager, weekday


@frappe.whitelist(methods=["GET"])
def get_day(date: str | None = None, standard: str | None = None) -> dict:
	require_manager()
	date = getdate(date or today())
	batches = None
	if standard:
		batches = [b.name for b in tuition.batches(standard)]
		batches += frappe.get_all("Weekly Plan", filters={"standard": standard}, pluck="batch", distinct=True)
		batches = list(set(batches)) or [""]
	slots = plans.slots_on(date, batches=batches)
	logs = {
		r.slot: r
		for r in frappe.get_all(
			"Class Log",
			filters={"date": date, "slot": ("in", [s["id"] for s in slots] or [""])},
			fields=["name", "slot", "status", "covered_summary", "remarks"],
		)
	}
	counts = {"total": len(slots), "Completed": 0, "Partially Completed": 0, "Not Taken": 0, "Not Marked": 0, "Unassigned": 0}
	for s in slots:
		log = logs.get(s["id"])
		s["log"] = {"name": log.name, "status": log.status, "summary": log.covered_summary or "", "remarks": log.remarks or ""} if log else None
		counts[log.status if log else "Not Marked"] += 1
		if not s["staff"]:
			counts["Unassigned"] += 1
	return {"date": str(date), "weekday": weekday(date), "is_today": date == getdate(today()), "counts": counts, "slots": slots}
