/**
 * One pastel per subject, as on the printed weekly chart. Class names are written out in full
 * so Tailwind keeps them in the build.
 */
export interface SubjectTone {
	card: string
	soft: string
	chip: string
	dot: string
	bar: string
	text: string
}

const TONES: Record<string, SubjectTone> = {
	pink: { card: "bg-pink-50 ring-pink-200", soft: "bg-pink-100/70", chip: "bg-pink-100 text-pink-800", dot: "bg-pink-400", bar: "bg-pink-400", text: "text-pink-800" },
	sky: { card: "bg-sky-50 ring-sky-200", soft: "bg-sky-100/70", chip: "bg-sky-100 text-sky-800", dot: "bg-sky-400", bar: "bg-sky-400", text: "text-sky-800" },
	violet: { card: "bg-violet-50 ring-violet-200", soft: "bg-violet-100/70", chip: "bg-violet-100 text-violet-800", dot: "bg-violet-400", bar: "bg-violet-400", text: "text-violet-800" },
	lime: { card: "bg-lime-50 ring-lime-200", soft: "bg-lime-100/70", chip: "bg-lime-100 text-lime-800", dot: "bg-lime-500", bar: "bg-lime-500", text: "text-lime-800" },
	amber: { card: "bg-amber-50 ring-amber-200", soft: "bg-amber-100/70", chip: "bg-amber-100 text-amber-800", dot: "bg-amber-400", bar: "bg-amber-400", text: "text-amber-800" },
	emerald: { card: "bg-emerald-50 ring-emerald-200", soft: "bg-emerald-100/70", chip: "bg-emerald-100 text-emerald-800", dot: "bg-emerald-400", bar: "bg-emerald-500", text: "text-emerald-800" },
	rose: { card: "bg-rose-50 ring-rose-200", soft: "bg-rose-100/70", chip: "bg-rose-100 text-rose-800", dot: "bg-rose-400", bar: "bg-rose-400", text: "text-rose-800" },
	indigo: { card: "bg-indigo-50 ring-indigo-200", soft: "bg-indigo-100/70", chip: "bg-indigo-100 text-indigo-800", dot: "bg-indigo-400", bar: "bg-indigo-500", text: "text-indigo-800" },
	orange: { card: "bg-orange-50 ring-orange-200", soft: "bg-orange-100/70", chip: "bg-orange-100 text-orange-800", dot: "bg-orange-400", bar: "bg-orange-400", text: "text-orange-800" },
	teal: { card: "bg-teal-50 ring-teal-200", soft: "bg-teal-100/70", chip: "bg-teal-100 text-teal-800", dot: "bg-teal-400", bar: "bg-teal-500", text: "text-teal-800" },
	slate: { card: "bg-slate-50 ring-slate-200", soft: "bg-slate-100/70", chip: "bg-slate-200 text-slate-800", dot: "bg-slate-400", bar: "bg-slate-500", text: "text-slate-800" },
}

let colorBySubject: Record<string, string> = {}

export function setSubjectColors(subjects: { name: string; color: string }[]): void {
	colorBySubject = Object.fromEntries(subjects.map((s) => [s.name, s.color]))
}

export function toneFor(subject: string | null | undefined): SubjectTone {
	return TONES[colorBySubject[subject || ""] || ""] ?? TONES.indigo!
}

export function toneByColor(color: string): SubjectTone {
	return TONES[color] ?? TONES.indigo!
}

export const GENDER_STYLE: Record<string, string> = {
	Girls: "bg-pink-100 text-pink-700",
	Boys: "bg-sky-100 text-sky-700",
	Mixed: "bg-plum-100 text-plum-700",
}
