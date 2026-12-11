<script setup lang="ts">
import { Check, Plus } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { getLessons, saveLog } from "@/api/sched"
import type { CoveredLesson, DaySlot, Lesson, LogStatus } from "@/api/types"
import AppButton from "@/components/ui/AppButton.vue"
import SheetDialog from "@/components/ui/SheetDialog.vue"
import { time12 } from "@/lib/format"
import { useToast } from "@/stores/toast"

/**
 * Mark a class as taken and tick the portions covered. Portions already done for the batch show
 * as done; saving only ever adds portions (undo on the Progress screen).
 */
const props = defineProps<{ open: boolean; slot: DaySlot | null; date: string }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const toast = useToast()

const status = ref<LogStatus>("Completed")
const remarks = ref("")
const syllabus = ref<Lesson[]>([])
const shown = ref<string[]>([])
const ticked = ref<Record<string, Set<string>>>({})
const wholeDone = ref<Record<string, boolean>>({})
const adding = ref("")
const saving = ref(false)

const done = computed(() => {
	const map: Record<string, Set<string>> = {}
	for (const l of props.slot?.planned_lessons ?? []) map[l.id] = new Set(l.done_portions)
	return map
})
const lessonById = computed(() => Object.fromEntries(syllabus.value.map((l) => [l.id, l])))
const shownLessons = computed(() => shown.value.map((id) => lessonById.value[id] || props.slot?.planned_lessons.find((l) => l.id === id)).filter(Boolean) as Lesson[])
const addable = computed(() => syllabus.value.filter((l) => !shown.value.includes(l.id)))

watch(
	() => props.open,
	async (open) => {
		if (!open || !props.slot) return
		const s = props.slot
		status.value = s.log?.status ?? "Completed"
		remarks.value = s.log?.remarks ?? ""
		const prior = s.log?.covered ?? []
		shown.value = [...new Set([...s.lessons, ...prior.map((c) => c.lesson)])]
		ticked.value = Object.fromEntries(shown.value.map((id) => [id, new Set(prior.find((c) => c.lesson === id)?.portions ?? [])]))
		wholeDone.value = Object.fromEntries(prior.map((c) => [c.lesson, !!c.lesson_completed]))
		adding.value = ""
		syllabus.value = []
		try {
			syllabus.value = await getLessons(s.standard, s.subject)
		} catch {
			/* the planned lessons are still shown */
		}
	},
	{ immediate: true },
)

function toggle(lesson: string, portion: string) {
	const set = new Set(ticked.value[lesson] ?? [])
	if (set.has(portion)) set.delete(portion)
	else set.add(portion)
	ticked.value = { ...ticked.value, [lesson]: set }
}
function tickAll(lesson: Lesson) {
	const pending = lesson.portions.filter((p) => !done.value[lesson.id]?.has(p.id)).map((p) => p.id)
	const set = ticked.value[lesson.id] ?? new Set()
	const all = pending.every((p) => set.has(p))
	ticked.value = { ...ticked.value, [lesson.id]: new Set(all ? [] : pending) }
}
function addLesson() {
	if (!adding.value) return
	shown.value = [...shown.value, adding.value]
	ticked.value = { ...ticked.value, [adding.value]: new Set() }
	adding.value = ""
}

async function submit() {
	if (!props.slot) return
	saving.value = true
	const covered: CoveredLesson[] =
		status.value === "Not Taken"
			? []
			: shownLessons.value
					.map((l) => ({ lesson: l.id, portions: [...(ticked.value[l.id] ?? [])], lesson_completed: !!wholeDone.value[l.id] }))
					.filter((c) => c.portions.length || c.lesson_completed)
	try {
		await saveLog({ date: props.date, slot: props.slot.id, status: status.value, covered, remarks: remarks.value })
		toast.success(status.value === "Not Taken" ? "Marked as not taken" : "Class saved, progress updated")
		emit("saved")
	} catch (e) {
		toast.error(e)
	} finally {
		saving.value = false
	}
}

const STATUSES: { key: LogStatus; label: string; cls: string }[] = [
	{ key: "Completed", label: "Completed", cls: "bg-emerald-600 text-white" },
	{ key: "Partially Completed", label: "Partly done", cls: "bg-amber-500 text-white" },
	{ key: "Not Taken", label: "Not taken", cls: "bg-rose-600 text-white" },
]
</script>

<template>
	<SheetDialog :open="open" :title="slot ? `${slot.subject} · ${slot.batch_title}` : 'Mark class'" @close="emit('close')">
		<div v-if="slot" class="space-y-5">
			<p class="text-xs text-ink-500">{{ slot.day }} {{ time12(slot.from_time) }} – {{ time12(slot.to_time) }}<span v-if="slot.activity"> · {{ slot.activity }}</span></p>

			<div>
				<p class="label">How did the class go?</p>
				<div class="grid grid-cols-3 gap-1.5 rounded-control bg-plum-50 p-1">
					<button
						v-for="s in STATUSES"
						:key="s.key"
						type="button"
						class="min-h-11 rounded-[10px] text-xs font-bold transition-colors"
						:class="status === s.key ? s.cls : 'text-ink-600 hover:bg-white'"
						:aria-pressed="status === s.key"
						@click="status = s.key"
					>
						{{ s.label }}
					</button>
				</div>
			</div>

			<div v-if="status !== 'Not Taken'" class="space-y-3">
				<p class="label !mb-0">Tick the portions you finished today</p>
				<p v-if="!shownLessons.length && !syllabus.length" class="rounded-control bg-slate-50 p-3 text-xs text-ink-500">
					No syllabus for {{ slot.subject }} ({{ slot.standard }}) yet. Ask the Schedule Manager to add the lessons; you can still save the class.
				</p>
				<div v-for="l in shownLessons" :key="l.id" class="rounded-control p-3 ring-1 ring-plum-100">
					<div class="flex items-start justify-between gap-2">
						<p class="text-sm font-bold text-ink-800">L{{ l.lesson_no }} · {{ l.title }}</p>
						<button v-if="l.portions.length" type="button" class="shrink-0 text-2xs font-bold text-plum-600 hover:underline" @click="tickAll(l)">Tick all</button>
					</div>
					<div v-if="l.portions.length" class="mt-2 flex flex-wrap gap-1.5">
						<template v-for="p in l.portions" :key="p.id">
							<span v-if="done[l.id]?.has(p.id)" class="chip bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200" title="Already done earlier">
								<Check class="h-3 w-3" />{{ p.title }}
							</span>
							<button
								v-else
								type="button"
								class="chip min-h-8 ring-1 transition-colors"
								:class="ticked[l.id]?.has(p.id) ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-700 ring-plum-200 hover:bg-plum-50'"
								:aria-pressed="!!ticked[l.id]?.has(p.id)"
								@click="toggle(l.id, p.id)"
							>
								<Check v-if="ticked[l.id]?.has(p.id)" class="h-3 w-3" />{{ p.title }}
							</button>
						</template>
					</div>
					<label v-else class="mt-2 flex items-center gap-2 text-xs font-semibold text-ink-700">
						<input v-model="wholeDone[l.id]" type="checkbox" class="h-4 w-4 rounded accent-plum-600" /> Whole lesson completed
					</label>
				</div>
				<div v-if="addable.length" class="flex gap-2">
					<select v-model="adding" class="field flex-1" aria-label="Add another lesson">
						<option value="">Taught another lesson? Pick it…</option>
						<option v-for="l in addable" :key="l.id" :value="l.id">L{{ l.lesson_no }} · {{ l.title }}</option>
					</select>
					<AppButton variant="secondary" :disabled="!adding" @click="addLesson"><Plus class="h-4 w-4" /> Add</AppButton>
				</div>
			</div>

			<div>
				<label class="label" for="mark-remarks">{{ status === "Not Taken" ? "Reason" : "Remarks (optional)" }}</label>
				<textarea id="mark-remarks" v-model="remarks" rows="2" class="field" :placeholder="status === 'Not Taken' ? 'e.g. Exam duty, holiday, students absent' : 'e.g. Test marks entered, 3 students absent'" />
			</div>
		</div>
		<template #footer>
			<AppButton variant="secondary" class="flex-1" @click="emit('close')">Cancel</AppButton>
			<AppButton class="flex-1" :loading="saving" @click="submit">Save</AppButton>
		</template>
	</SheetDialog>
</template>
