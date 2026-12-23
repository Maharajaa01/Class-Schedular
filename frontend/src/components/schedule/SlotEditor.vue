<script setup lang="ts">
import { computed, ref, watch } from "vue"

import { PORTION_FIELDS, type Lesson, type Slot } from "@/api/types"
import AppButton from "@/components/ui/AppButton.vue"
import SheetDialog from "@/components/ui/SheetDialog.vue"
import { WEEKDAYS } from "@/lib/format"
import { toneFor } from "@/lib/subjects"
import { useMasters } from "@/stores/masters"

/**
 * Add or edit one class in a weekly plan. A new class can be added to several days at once
 * (the same period every day is common); editing changes only that one slot.
 */
const props = defineProps<{ open: boolean; slot: Slot | null; day: string; lessons: Lesson[]; standard?: string | null }>()
const emit = defineEmits<{ close: []; save: [slots: Slot[]]; remove: [] }>()
const masters = useMasters()

const ACTIVITIES = ["Class", "Test", "Class + Test", "Test + Class", "1M Study + Test", "Study", "Revision", "Doubt Clearing"]

const blank = (): Slot => ({
	day: props.day,
	from_time: "",
	to_time: "",
	subject: "",
	staff: null,
	staff_name: null,
	activity: "",
	lessons: [],
	test_portion: "",
	homework: "",
	completed_portion: "",
	excellent_portion: "",
	test: "",
	remarks: "",
})
const form = ref<Slot>(blank())
const days = ref<string[]>([])
const error = ref("")
const isNew = computed(() => !props.slot)

watch(
	() => props.open,
	(open) => {
		if (!open) return
		form.value = props.slot ? { ...props.slot, lessons: [...props.slot.lessons] } : blank()
		days.value = [props.slot?.day ?? props.day]
		error.value = ""
	},
	{ immediate: true },
)

// only the subjects this batch's standard studies (plus the slot's own, if it was set before)
const subjects = computed(() => {
	const list = masters.subjectsFor(props.standard)
	const current = form.value.subject
	if (current && !list.some((s) => s.name === current)) {
		const s = masters.subjects.find((x) => x.name === current)
		if (s) return [...list, s]
	}
	return list
})
const subjectLessons = computed(() => props.lessons.filter((l) => l.subject === form.value.subject))
function toggleLesson(id: string) {
	const set = new Set(form.value.lessons)
	if (set.has(id)) set.delete(id)
	else set.add(id)
	form.value.lessons = subjectLessons.value.map((l) => l.id).filter((x) => set.has(x))
}
function toggleDay(d: string) {
	days.value = days.value.includes(d) ? days.value.filter((x) => x !== d) : [...days.value, d]
}
watch(
	() => form.value.subject,
	() => {
		const valid = new Set(subjectLessons.value.map((l) => l.id))
		form.value.lessons = form.value.lessons.filter((x) => valid.has(x))
	},
)

function submit() {
	error.value = ""
	const f = form.value
	if (!f.subject) return void (error.value = "Choose a subject.")
	if (!f.from_time || !f.to_time) return void (error.value = "Enter the start and end time.")
	if (f.from_time >= f.to_time) return void (error.value = "The end time must be after the start time.")
	if (!days.value.length) return void (error.value = "Choose at least one day.")
	f.staff_name = masters.staff.find((s) => s.name === f.staff)?.employee_name ?? null
	if (isNew.value) emit("save", days.value.map((d) => ({ ...f, day: d, lessons: [...f.lessons] })))
	else emit("save", [{ ...f, day: days.value[0]! }])
}
</script>

<template>
	<SheetDialog :open="open" :title="isNew ? 'Add a class' : 'Edit class'" @close="emit('close')">
		<form class="space-y-4" novalidate @submit.prevent="submit">
			<div>
				<p class="label">{{ isNew ? "Days (pick several to repeat)" : "Day" }}</p>
				<div class="grid grid-cols-7 gap-1">
					<button
						v-for="d in WEEKDAYS"
						:key="d"
						type="button"
						class="min-h-10 rounded-[10px] text-xs font-bold ring-1 transition-colors"
						:class="days.includes(d) ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-600 ring-plum-100 hover:bg-plum-50'"
						:aria-pressed="days.includes(d)"
						@click="isNew ? toggleDay(d) : (days = [d])"
					>
						{{ d.slice(0, 3) }}
					</button>
				</div>
			</div>

			<div class="grid grid-cols-2 gap-3">
				<div>
					<label class="label" for="slot-from">From</label>
					<input id="slot-from" v-model="form.from_time" type="time" class="field" required />
				</div>
				<div>
					<label class="label" for="slot-to">To</label>
					<input id="slot-to" v-model="form.to_time" type="time" class="field" required />
				</div>
			</div>

			<div>
				<p class="label">Subject</p>
				<div class="flex flex-wrap gap-1.5">
					<button
						v-for="s in subjects"
						:key="s.name"
						type="button"
						class="chip min-h-9 px-3 text-xs ring-1"
						:class="form.subject === s.name ? 'bg-plum-600 text-white ring-plum-600' : [toneFor(s.name).chip, 'ring-transparent']"
						:aria-pressed="form.subject === s.name"
						@click="form.subject = s.name"
					>
						{{ s.subject_name }}
					</button>
				</div>
			</div>

			<div class="grid gap-3 sm:grid-cols-2">
				<div>
					<label class="label" for="slot-staff">Teacher</label>
					<select id="slot-staff" v-model="form.staff" class="field">
						<option :value="null">Not assigned yet</option>
						<option v-for="s in masters.staff" :key="s.name" :value="s.name">{{ s.employee_name }}{{ s.designation ? ` · ${s.designation}` : "" }}</option>
					</select>
				</div>
				<div>
					<label class="label" for="slot-activity">Activity</label>
					<input id="slot-activity" v-model="form.activity" list="activity-list" class="field" placeholder="e.g. Test + Class" />
					<datalist id="activity-list"><option v-for="a in ACTIVITIES" :key="a" :value="a" /></datalist>
				</div>
			</div>

			<div v-if="form.subject">
				<p class="label">Lessons to cover</p>
				<p v-if="!subjectLessons.length" class="text-2xs text-ink-400">No lessons for {{ form.subject }} in BB Academy yet. Add them there to track progress.</p>
				<div v-else class="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto">
					<button
						v-for="l in subjectLessons"
						:key="l.id"
						type="button"
						class="chip min-h-8 ring-1"
						:class="form.lessons.includes(l.id) ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-700 ring-plum-200'"
						:aria-pressed="form.lessons.includes(l.id)"
						@click="toggleLesson(l.id)"
					>
						L{{ l.lesson_no }} {{ l.title }}
					</button>
				</div>
			</div>

			<fieldset class="space-y-3 rounded-control bg-plum-50/60 p-3">
				<legend class="sr-only">Study plan</legend>
				<div v-for="f in PORTION_FIELDS" :key="f.key">
					<label class="label" :for="`slot-${f.key}`">{{ f.short }} <span class="font-normal text-ink-400">– {{ f.long }}</span></label>
					<textarea :id="`slot-${f.key}`" v-model="form[f.key]" rows="1" class="field min-h-[2.75rem]" :placeholder="f.key === 'homework' ? 'e.g. Ln 1 to 11 / Write any 10 sums' : ''" />
				</div>
				<div>
					<label class="label" for="slot-remarks">Note</label>
					<textarea id="slot-remarks" v-model="form.remarks" rows="1" class="field min-h-[2.75rem]" placeholder="e.g. Two target model only" />
				</div>
			</fieldset>

			<p v-if="error" role="alert" class="rounded-control bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">{{ error }}</p>
			<button type="submit" class="hidden" />
		</form>
		<template #footer>
			<AppButton v-if="!isNew" variant="quiet-danger" @click="emit('remove')">Remove</AppButton>
			<AppButton variant="secondary" class="flex-1" @click="emit('close')">Cancel</AppButton>
			<AppButton class="flex-1" @click="submit">{{ isNew && days.length > 1 ? `Add to ${days.length} days` : "Done" }}</AppButton>
		</template>
	</SheetDialog>
</template>
