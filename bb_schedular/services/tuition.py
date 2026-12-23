"""Standards, subjects, batches, lessons and portions, read live from BB Academy.

The tuition app (bb_tution_management) owns this data; this app stores none of it. Weekly plans,
class logs and progress refer to it by name:

- standard / subject: the tuition Standard / Subject name
- batch: "STANDARD|BATCH|GENDER", e.g. "10TH|II|Girls" (self-describing, so old plans still
  read correctly after the last student leaves a batch)
- lesson: the tuition Lesson name; portion: the tuition Portion name (e.g. "2M")

While the apps are on different sites the data comes over HTTP (Schedule Settings holds the
API key) and is cached for a few minutes; a last good copy is kept in case the tuition site is
unreachable. When both apps are installed on one site it is read directly, with no HTTP.
"""

import re

import frappe
import requests
from frappe.utils import cint

from bb_schedular.constants import SUBJECT_COLORS

REMOTE_METHOD = "bb_tution_management.schedule_api.get_masters"
CACHE_KEY = "bb_schedular:tuition_masters"
LAST_GOOD_KEY = "bb_schedular:tuition_masters:last_good"
TTL = 10 * 60
SHORT_NAMES = {"தமிழ்": "TAM"}


class TuitionError(Exception):
	pass


# ------------------------------------------------------------------ loading
def _is_local() -> bool:
	return "bb_tution_management" in frappe.get_installed_apps()


def _fetch() -> dict:
	if _is_local():
		from bb_tution_management.schedule_api import build_masters

		return build_masters()

	settings = frappe.get_single("Schedule Settings")
	base_url = (settings.tuition_site_url or "").rstrip("/")
	api_secret = settings.get_password("api_secret", raise_exception=False)
	if not (base_url and settings.api_key and api_secret):
		raise TuitionError("BB Academy is not connected. Fill in the API key and secret in Schedule Settings.")
	try:
		response = requests.post(
			f"{base_url}/api/method/{REMOTE_METHOD}",
			headers={"Authorization": f"token {settings.api_key}:{api_secret}", "Accept": "application/json"},
			timeout=cint(settings.timeout) or 30,
		)
	except requests.RequestException as e:
		raise TuitionError(f"Could not reach BB Academy ({base_url}).") from e
	if response.status_code in (401, 403):
		raise TuitionError("BB Academy refused the API key. Check the key, secret and that user's read access.")
	try:
		payload = response.json()
	except ValueError as e:
		raise TuitionError(f"BB Academy answered with HTTP {response.status_code}.") from e
	if response.status_code != 200 or "message" not in payload:
		raise TuitionError(f"BB Academy answered with HTTP {response.status_code}.")
	return payload["message"]


def _raw() -> dict:
	cache = frappe.cache()
	data = cache.get_value(CACHE_KEY)
	if data is not None:
		return data
	try:
		data = _fetch()
	except TuitionError as e:
		data = cache.get_value(LAST_GOOD_KEY)
		if data is None:
			frappe.throw(str(e), title="BB Academy")
		frappe.log_error(title="BB Schedule: BB Academy unreachable, using last good data", message=str(e))
		cache.set_value(CACHE_KEY, data, expires_in_sec=60)
		return data
	cache.set_value(CACHE_KEY, data, expires_in_sec=TTL)
	cache.set_value(LAST_GOOD_KEY, data)
	return data


def refresh() -> None:
	"""Drop the cached copy so the next read fetches fresh data (keeps the last good copy)."""
	frappe.cache().delete_value(CACHE_KEY)
	if hasattr(frappe.local, "bb_schedular_masters"):
		del frappe.local.bb_schedular_masters


def _natural(text: str):
	return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", text or "")]


def _index() -> frappe._dict:
	"""The raw payload shaped for this app, built once per request."""
	cached = getattr(frappe.local, "bb_schedular_masters", None)
	if cached is not None:
		return cached
	raw = _raw()

	subjects = [
		frappe._dict(
			name=name,
			subject_name=name,
			short_name=SHORT_NAMES.get(name, name[:3].upper()),
			color=SUBJECT_COLORS[i % len(SUBJECT_COLORS)],
			sort_order=i + 1,
			is_active=1,
		)
		for i, name in enumerate(sorted(raw.get("subjects", []), key=_natural))
	]
	standards = [
		frappe._dict(
			name=s["name"],
			standard_name=s["name"],
			group=s.get("group"),
			sort_order=cint(s.get("academic_order")),
			is_active=1,
			subjects=s.get("subjects") or [],
		)
		for s in raw.get("standards", [])
	]
	batches = [
		frappe._dict(**batch_info(b["name"]), sort_order=i + 1, is_active=1, students=b.get("students") or 0)
		for i, b in enumerate(raw.get("batches", []))
	]

	groups: dict[tuple, list] = {}
	for l in raw.get("lessons", []):
		groups.setdefault((l["standard"], l["subject"]), []).append(l)
	lessons: dict[str, dict] = {}
	by_group: dict[tuple, list] = {}
	for key, rows in groups.items():
		rows.sort(key=lambda l: (cint(l.get("order")) or 10**6, _natural(l["title"])))
		by_group[key] = []
		for no, l in enumerate(rows, 1):
			lesson = {
				"id": l["name"],
				"standard": l["standard"],
				"subject": l["subject"],
				"lesson_no": no,
				"title": l["title"],
				"planned_periods": 0,
				"portions": [{"id": p, "title": p} for p in l.get("portions") or []],
			}
			lessons[lesson["id"]] = lesson
			by_group[key].append(lesson)

	out = frappe._dict(
		standards=standards,
		subjects=subjects,
		batches=batches,
		lessons=lessons,
		lessons_by_group=by_group,
		portions=raw.get("portions", []),
	)
	frappe.local.bb_schedular_masters = out
	return out


# ------------------------------------------------------------------ reads
def standards() -> list:
	return _index().standards


def subjects() -> list:
	return _index().subjects


def subjects_of(standard: str) -> list[str]:
	return next((s.subjects for s in standards() if s.name == standard), [])


def batches(standard: str | None = None) -> list:
	rows = _index().batches
	return [b for b in rows if b.standard == standard] if standard else rows


def batch_info(key: str) -> dict:
	"""Split a batch key ("10TH|II|Girls"); works without a fetch."""
	parts = (key or "").split("|")
	if len(parts) != 3 or not all(parts):
		frappe.throw(f"Unknown batch {key!r}.", frappe.DoesNotExistError)
	standard, batch_name, gender = parts
	return {
		"name": key,
		"standard": standard,
		"batch_name": batch_name,
		"gender": gender,
		"batch_title": f"{standard} · Batch {batch_name} · {gender}",
	}


def lessons_for(standard: str, subject: str | None = None) -> list[dict]:
	groups = _index().lessons_by_group
	if subject:
		return list(groups.get((standard, subject), []))
	out = []
	for (std, subj), rows in sorted(groups.items(), key=lambda kv: _natural(kv[0][1])):
		if std == standard:
			out.extend(rows)
	return out


def lessons_by_id(ids) -> dict[str, dict]:
	lessons = _index().lessons
	return {i: lessons[i] for i in ids or [] if i in lessons}
