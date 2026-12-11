import { defineStore } from "pinia"

import { getBoot } from "@/api/sched"
import type { Boot } from "@/api/types"

/** First real name word, skipping initials ("S PREETHI" -> "Preethi"). */
export function greetingName(full: string): string {
	const words = full.trim().split(/\s+/).filter(Boolean)
	const word = words.find((w) => w.replace(/\./g, "").length > 2) ?? words[0] ?? ""
	return word ? word[0]!.toUpperCase() + word.slice(1).toLowerCase() : ""
}

let inflight: Promise<void> | null = null

export const useSession = defineStore("session", {
	state: () => ({ boot: null as Boot | null, error: "" }),
	getters: {
		isManager: (s) => !!s.boot?.manager,
		isTeacher: (s) => !!s.boot?.employee,
		firstName: (s) => greetingName(s.boot?.employee?.employee_name || s.boot?.full_name || ""),
		displayName: (s) => (s.boot?.employee?.employee_name || s.boot?.full_name || s.boot?.user || "").trim(),
		roleLabel: (s) => (s.boot?.manager ? "Schedule Manager" : s.boot?.employee?.designation || "Teacher"),
	},
	actions: {
		load() {
			if (inflight) return inflight
			this.error = ""
			inflight = getBoot()
				.then((boot) => {
					this.boot = boot
				})
				.catch((e) => {
					this.error = (e as Error).message
				})
				.finally(() => {
					inflight = null
				})
			return inflight
		},
	},
})
