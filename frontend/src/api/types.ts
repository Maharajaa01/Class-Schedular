export interface Employee {
	name: string
	employee_name: string
	image?: string | null
	department?: string | null
	designation?: string | null
	gender?: string | null
}

export interface Boot {
	user: string
	full_name: string
	has_access: boolean
	employee: Employee | null
	manager: boolean
	today: string
	weekday: string
}

export type LessonStatus = "Not Started" | "In Progress" | "Completed"
export type LogStatus = "Completed" | "Partially Completed" | "Not Taken"

export interface Portion {
	id: string
	title: string
}

export interface Lesson {
	id: string
	standard: string
	subject: string
	lesson_no: number
	title: string
	planned_periods: number
	portions: Portion[]
}

export interface LessonState {
	status: LessonStatus
	done_portions: string[]
	portions_total: number
	portions_done: number
	completed_on: string | null
}

export type LessonWithState = Lesson & LessonState

export interface Summary {
	lessons_total: number
	lessons_completed: number
	lessons_in_progress: number
	lessons_pending: number
	portions_total: number
	portions_done: number
	portions_pending: number
	percent: number
}

/** The portion fields printed on the weekly chart. */
export const PORTION_FIELDS = [
	{ key: "test_portion", short: "Test Portion", long: "Test portion" },
	{ key: "homework", short: "HW", long: "Homework" },
	{ key: "completed_portion", short: "Com", long: "Completed portion" },
	{ key: "excellent_portion", short: "Ex", long: "Excellent portion" },
	{ key: "test", short: "Test", long: "Test / revision" },
] as const
export type PortionKey = (typeof PORTION_FIELDS)[number]["key"]

export interface Slot {
	id?: string
	plan?: string
	day: string
	from_time: string
	to_time: string
	subject: string
	staff: string | null
	staff_name: string | null
	activity: string
	lessons: string[]
	test_portion: string
	homework: string
	completed_portion: string
	excellent_portion: string
	test: string
	remarks: string
	batch?: string
	batch_title?: string
	standard?: string
	gender?: string
}

export interface CoveredLesson {
	lesson: string
	portions: string[]
	lesson_completed?: boolean
}

export interface ClassLog {
	name: string
	status: LogStatus
	covered?: CoveredLesson[]
	summary: string
	remarks: string
}

export interface DaySlot extends Slot {
	id: string
	batch: string
	batch_title: string
	standard: string
	gender: string
	log: ClassLog | null
	planned_lessons: LessonWithState[]
	subject_progress: Summary | null
}

export interface DayData {
	date: string
	weekday: string
	is_today: boolean
	staff: string | null
	slots: DaySlot[]
}

export interface WeekData {
	start: string
	staff: string | null
	days: { date: string; weekday: string; slots: (Slot & { id: string; batch_title: string; log_status: LogStatus | null })[] }[]
}

export interface ProgressCard extends Summary {
	batch: string
	batch_title: string
	standard: string
	gender: string
	subject: string
	next_lesson: { lesson_no: number; title: string; pending: number } | null
}

export interface ProgressDetail {
	batch: { name: string; batch_title: string; standard: string; gender: string }
	subject: string
	can_edit: boolean
	lessons: LessonWithState[]
	summary: Summary
	recent_logs: { name: string; date: string; status: LogStatus; staff_name: string; covered_summary: string; remarks: string; from_time: string; to_time: string }[]
}

export interface Standard {
	name: string
	standard_name: string
	group?: string | null
	sort_order: number
	is_active: number
	/** subjects taught in this standard (BB Academy); pickers offer only these */
	subjects: string[]
}
export interface Subject {
	name: string
	subject_name: string
	short_name: string
	color: string
	sort_order: number
	is_active: number
}
export interface Batch {
	name: string
	batch_title: string
	standard: string
	batch_name: string
	gender: string
	sort_order: number
	is_active: number
	/** active students in this batch on BB Academy */
	students?: number
}
export interface StaffMember {
	name: string
	employee_name: string
	designation: string | null
	department: string | null
	user_id: string | null
	gender: string | null
}
export interface Masters {
	standards: Standard[]
	subjects: Subject[]
	batches: Batch[]
	genders: string[]
	colors: string[]
	staff?: StaffMember[]
}

export interface Plan {
	name: string
	batch: string
	batch_title: string
	standard: string
	gender: string
	effective_from: string | null
	effective_to: string | null
	is_active: number
	notes: string
	slots: Slot[]
}

export interface PlanData {
	batch: { name: string; batch_title: string; standard: string; gender: string; batch_name: string }
	plan: Plan | null
	history: { name: string; effective_from: string; effective_to: string | null; is_active: number }[]
	lessons: Lesson[]
}

export interface BoardData {
	standard: string
	days: string[]
	batches: { name: string; batch_title: string; batch_name: string; gender: string; standard: string; plan: Plan | null }[]
}

export interface OverviewDay {
	date: string
	weekday: string
	is_today: boolean
	counts: Record<string, number>
	slots: (DaySlot & { log: ClassLog | null })[]
}
