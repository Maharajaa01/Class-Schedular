"""Schedule API responses and the session-bound /schedule page are never stored in shared caches."""

API_PREFIX = "/api/method/bb_schedular."
APP = "/schedule"


def after_request(response, request):
	path = request.path or ""
	if path.startswith(API_PREFIX) or path == APP or path.startswith(APP + "/"):
		response.headers["Cache-Control"] = "private, no-store, max-age=0"
		response.headers["Pragma"] = "no-cache"
		response.headers["X-Content-Type-Options"] = "nosniff"
	elif path == "/schedule_sw.js":
		response.headers["Cache-Control"] = "no-cache, max-age=0"
	return response
