import { defineStore } from "pinia"

import { getMasters } from "@/api/sched"
import type { Masters } from "@/api/types"
import { setSubjectColors } from "@/lib/subjects"

let inflight: Promise<Masters> | null = null

/** Standards, subjects, batches (and staff for managers), loaded once and refreshed after edits. */
export const useMasters = defineStore("masters", {
	state: () => ({ data: null as Masters | null }),
	getters: {
		standards: (s) => s.data?.standards ?? [],
		activeStandards: (s) => (s.data?.standards ?? []).filter((x) => x.is_active),
		subjects: (s) => s.data?.subjects ?? [],
		activeSubjects: (s) => (s.data?.subjects ?? []).filter((x) => x.is_active),
		batches: (s) => s.data?.batches ?? [],
		staff: (s) => s.data?.staff ?? [],
		/** Active subjects taught in ``standard`` (all active subjects if the standard has none listed). */
		subjectsFor: (s) => (standard?: string | null) => {
			const active = (s.data?.subjects ?? []).filter((x) => x.is_active)
			const std = (s.data?.standards ?? []).find((x) => x.name === standard)
			if (!std?.subjects?.length) return active
			const taught = new Set(std.subjects)
			return active.filter((x) => taught.has(x.name))
		},
	},
	actions: {
		async load(force = false): Promise<Masters> {
			if (this.data && !force) return this.data
			if (!inflight) {
				inflight = getMasters()
					.then((d) => {
						this.data = d
						setSubjectColors(d.subjects)
						return d
					})
					.finally(() => {
						inflight = null
					})
			}
			return inflight
		},
	},
})
