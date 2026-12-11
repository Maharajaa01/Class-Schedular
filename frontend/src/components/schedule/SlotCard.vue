<script setup lang="ts">
import { CheckCircle2, ClipboardCheck, Clock, Users } from "lucide-vue-next"
import { computed } from "vue"

import type { DaySlot } from "@/api/types"
import AppButton from "@/components/ui/AppButton.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import ProgressBar from "@/components/ui/ProgressBar.vue"
import StatusPill from "@/components/ui/StatusPill.vue"
import { duration, time12 } from "@/lib/format"
import { toneFor } from "@/lib/subjects"

import PortionLines from "./PortionLines.vue"

const props = defineProps<{ slot: DaySlot; phase?: "now" | "next" | "past" | "later"; canMark?: boolean; showStaff?: boolean }>()
defineEmits<{ mark: [] }>()

const tone = computed(() => toneFor(props.slot.subject))
const pill = computed(() => props.slot.log?.status || (props.phase === "now" ? "Now" : props.phase === "next" ? "Next" : props.phase === "past" ? "Not Marked" : ""))
const sp = computed(() => props.slot.subject_progress)
</script>

<template>
	<article class="overflow-hidden rounded-panel ring-1 transition-shadow" :class="[tone.card, phase === 'now' ? 'shadow-card ring-2 ring-plum-500' : '']">
		<div class="flex items-start gap-3 p-4">
			<div class="min-w-0 flex-1">
				<div class="flex flex-wrap items-center gap-2">
					<h3 class="text-lg font-extrabold" :class="tone.text">{{ slot.subject }}</h3>
					<span v-if="slot.activity" class="chip bg-white/80 text-ink-700 ring-1 ring-black/5">{{ slot.activity }}</span>
					<StatusPill :status="pill" />
				</div>
				<p class="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm font-semibold text-ink-700">
					<Users class="h-4 w-4 text-ink-400" />{{ slot.batch_title }}
					<GenderTag :gender="slot.gender" />
				</p>
				<p class="mt-1 flex items-center gap-1.5 text-xs text-ink-500 lg:hidden">
					<Clock class="h-3.5 w-3.5" /> {{ time12(slot.from_time) }} – {{ time12(slot.to_time) }} · {{ duration(slot.from_time, slot.to_time) }}
				</p>
				<p v-if="showStaff" class="mt-1 text-xs font-semibold text-ink-600">{{ slot.staff_name || "No teacher assigned" }}</p>
			</div>
		</div>

		<div v-if="slot.planned_lessons.length" class="space-y-2 px-4 pb-3">
			<p class="eyebrow">Lesson for today</p>
			<div v-for="l in slot.planned_lessons" :key="l.id" class="rounded-control bg-white/85 p-3 ring-1 ring-black/5">
				<div class="flex items-start justify-between gap-2">
					<p class="text-sm font-bold text-ink-800">L{{ l.lesson_no }} · {{ l.title }}</p>
					<StatusPill :status="l.status" />
				</div>
				<p v-if="l.portions_total" class="mt-1 text-xs text-ink-500">{{ l.portions_done }} of {{ l.portions_total }} portions done</p>
				<div v-if="l.portions.length" class="mt-2 flex flex-wrap gap-1.5">
					<span
						v-for="p in l.portions"
						:key="p.id"
						class="chip ring-1"
						:class="l.done_portions.includes(p.id) ? 'bg-emerald-50 text-emerald-700 ring-emerald-200 line-through decoration-emerald-400/70' : 'bg-white text-ink-700 ring-plum-100'"
					>
						{{ p.title }}
					</span>
				</div>
			</div>
		</div>

		<div class="mx-4 mb-3 rounded-control bg-white/70 p-3 ring-1 ring-black/5" v-if="slot.test_portion || slot.homework || slot.completed_portion || slot.excellent_portion || slot.test || slot.remarks">
			<PortionLines :slot="slot" />
		</div>

		<div v-if="slot.log?.summary || slot.log?.remarks" class="mx-4 mb-3 flex gap-2 rounded-control bg-emerald-50/80 p-3 text-xs text-emerald-900 ring-1 ring-emerald-100">
			<CheckCircle2 class="h-4 w-4 shrink-0 text-emerald-600" />
			<p class="whitespace-pre-line">{{ [slot.log?.summary, slot.log?.remarks].filter(Boolean).join("\n") }}</p>
		</div>

		<div class="flex flex-wrap items-center gap-3 border-t border-black/5 bg-white/60 px-4 py-3">
			<div v-if="sp && sp.lessons_total" class="min-w-[10rem] flex-1">
				<div class="mb-1 flex justify-between text-2xs font-semibold text-ink-600">
					<span>{{ slot.subject }}: {{ sp.lessons_completed }}/{{ sp.lessons_total }} lessons</span>
					<span>{{ sp.portions_pending }} portions pending</span>
				</div>
				<ProgressBar :value="sp.percent" :tone="tone.bar" :label="`${sp.percent}% of the syllabus done`" />
			</div>
			<p v-else class="flex-1 text-2xs text-ink-400">No syllabus added for {{ slot.subject }} yet.</p>
			<AppButton v-if="canMark" size="sm" :variant="slot.log ? 'secondary' : 'primary'" @click="$emit('mark')">
				<ClipboardCheck class="h-4 w-4" /> {{ slot.log ? "Update" : "Mark class" }}
			</AppButton>
		</div>
	</article>
</template>
