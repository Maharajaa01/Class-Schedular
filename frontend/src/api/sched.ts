import { call } from "./client"
import type {
	BoardData,
	Boot,
	CoveredLesson,
	DayData,
	Lesson,
	LessonWithState,
	LogStatus,
	Masters,
	OverviewDay,
	Plan,
	PlanData,
	ProgressCard,
	ProgressDetail,
	Slot,
	WeekData,
} from "./types"

const post = { method: "POST" as const }

export const getBoot = () => call<Boot>("session.get_boot")

// teacher
export const getDay = (date?: string, staff?: string) => call<DayData>("teacher.get_day", { date, staff })
export const getWeek = (start?: string, staff?: string) => call<WeekData>("teacher.get_week", { start, staff })
export const saveLog = (args: { date: string; slot: string; status: LogStatus; covered: CoveredLesson[]; remarks: string }) =>
	call<{ name: string; status: LogStatus }>("teacher.save_log", args, post)

// progress
export const getProgressOverview = (scope: "mine" | "all", standard?: string) =>
	call<{ cards: ProgressCard[]; scope: string }>("progress.get_overview", { scope, standard })
export const getProgressDetail = (batch: string, subject: string) => call<ProgressDetail>("progress.get_detail", { batch, subject })
export const saveLessonProgress = (batch: string, lesson: string, done_portions: string[], lesson_completed?: boolean) =>
	call<LessonWithState>("progress.save_lesson", { batch, lesson, done_portions, lesson_completed }, post)

// setup
export const getMasters = () => call<Masters>("setup.get_masters")
export const saveStandard = (args: Record<string, unknown>) => call<string>("setup.save_standard", args, post)
export const saveSubject = (args: Record<string, unknown>) => call<string>("setup.save_subject", args, post)
export const saveBatch = (args: Record<string, unknown>) => call<string>("setup.save_batch", args, post)
export const deleteMaster = (doctype: string, name: string) => call<null>("setup.delete_master", { doctype, name }, post)
export const getLessons = (standard: string, subject: string) => call<Lesson[]>("setup.get_lessons", { standard, subject })
export const saveLesson = (args: { name?: string; standard: string; subject: string; lesson_no: number; title: string; portions: { id?: string; title: string }[]; planned_periods?: number }) =>
	call<Lesson>("setup.save_lesson", args, post)
export const bulkAddLessons = (standard: string, subject: string, text: string) => call<Lesson[]>("setup.bulk_add_lessons", { standard, subject, text }, post)

// planner
export const getBoard = (standard: string) => call<BoardData>("planner.get_board", { standard })
export const getPlan = (batch: string, plan?: string) => call<PlanData>("planner.get_plan", { batch, plan })
export const savePlan = (args: { batch: string; plan?: string; slots: Slot[]; effective_from?: string | null; effective_to?: string | null; notes?: string; is_active?: number }) =>
	call<Plan>("planner.save_plan", args, post)
export const copyPlan = (plan: string, batches: string[], include_staff: boolean) =>
	call<{ copied_to: string[] }>("planner.copy_plan", { plan, batches, include_staff: include_staff ? 1 : 0 }, post)
export const startNewVersion = (plan: string, effective_from: string) => call<Plan>("planner.start_new_version", { plan, effective_from }, post)

// overview
export const getOverviewDay = (date?: string, standard?: string) => call<OverviewDay>("overview.get_day", { date, standard })
