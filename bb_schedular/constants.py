"""Names shared by the backend. Change role names here only."""

# Configures standards, batches, subjects, syllabus and weekly plans; sees every teacher's day.
ROLE_SCHEDULE_MANAGER = "Schedule Manager"
MANAGER_ROLES = (ROLE_SCHEDULE_MANAGER, "System Manager")

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
GENDERS = ("Girls", "Boys", "Mixed")
SUBJECT_COLORS = ("pink", "sky", "violet", "lime", "amber", "emerald", "rose", "indigo", "orange", "teal", "slate")


class LogStatus:
	COMPLETED = "Completed"
	PARTIAL = "Partially Completed"
	NOT_TAKEN = "Not Taken"
	ALL = (COMPLETED, PARTIAL, NOT_TAKEN)


class LessonStatus:
	NOT_STARTED = "Not Started"
	IN_PROGRESS = "In Progress"
	COMPLETED = "Completed"
