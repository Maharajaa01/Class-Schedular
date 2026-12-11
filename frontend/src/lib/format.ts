/** Dates travel as "YYYY-MM-DD" and times as "HH:MM", always in the academy's local time. */

export const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"] as const

export function parseDate(s: string): Date {
	const [y, m, d] = s.split("-").map(Number)
	return new Date(y!, (m ?? 1) - 1, d ?? 1)
}

export function isoDate(d: Date): string {
	const pad = (n: number) => String(n).padStart(2, "0")
	return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function todayIso(): string {
	return isoDate(new Date())
}

export function addDays(s: string, n: number): string {
	const d = parseDate(s)
	d.setDate(d.getDate() + n)
	return isoDate(d)
}

export function mondayOf(s: string): string {
	const d = parseDate(s)
	const dow = (d.getDay() + 6) % 7
	return addDays(s, -dow)
}

export function weekdayOf(s: string): string {
	return WEEKDAYS[(parseDate(s).getDay() + 6) % 7]!
}

export function longDate(s: string): string {
	return parseDate(s).toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" })
}

export function shortDate(s: string | null | undefined): string {
	if (!s) return ""
	return parseDate(s).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })
}

export function dayNum(s: string): string {
	return String(parseDate(s).getDate())
}

/** "14:30" -> "2:30 PM" */
export function time12(t: string | null | undefined): string {
	if (!t) return ""
	const [h, m] = t.split(":").map(Number)
	const hh = ((h! + 11) % 12) + 1
	return `${hh}:${String(m).padStart(2, "0")} ${h! >= 12 ? "PM" : "AM"}`
}

export function toMinutes(t: string): number {
	const [h, m] = t.split(":").map(Number)
	return (h ?? 0) * 60 + (m ?? 0)
}

export function nowMinutes(): number {
	const d = new Date()
	return d.getHours() * 60 + d.getMinutes()
}

export function duration(from: string, to: string): string {
	const mins = toMinutes(to) - toMinutes(from)
	if (mins <= 0) return ""
	const h = Math.floor(mins / 60)
	const m = mins % 60
	return h ? (m ? `${h} h ${m} min` : `${h} h`) : `${m} min`
}

export function greeting(): string {
	const h = new Date().getHours()
	return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening"
}
