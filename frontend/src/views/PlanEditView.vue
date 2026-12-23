<script setup lang="ts">
import { CalendarPlus, Copy, Plus, Save } from "lucide-vue-next"
import { computed, onBeforeUnmount, ref } from "vue"
import { onBeforeRouteLeave } from "vue-router"

import { copyPlan, getPlan, savePlan, startNewVersion } from "@/api/sched"
import type { Slot } from "@/api/types"
import PortionLines from "@/components/schedule/PortionLines.vue"
import SlotEditor from "@/components/schedule/SlotEditor.vue"
import AppButton from "@/components/ui/AppButton.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import SheetDialog from "@/components/ui/SheetDialog.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import { WEEKDAYS, addDays, duration, shortDate, time12, todayIso, weekdayOf } from "@/lib/format"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useConfirm } from "@/stores/confirm"
import { useMasters } from "@/stores/masters"
import { useToast } from "@/stores/toast"

const props = defineProps<{ batch: string }>()
const masters = useMasters()
const toast = useToast()
const confirm = useConfirm()

const planName = ref<string | undefined>()
const { data, loading, error, load } = useLoad(async () => {
	const d = await getPlan(props.batch, planName.value)
	reset(d.plan)
	return d
})

// local, unsaved copy of the plan
const slots = ref<Slot[]>([])
const effectiveFrom = ref(todayIso())
const effectiveTo = ref<string | null>(null)
const notes = ref("")
const dirty = ref(false)
function reset(plan: { slots: Slot[]; effective_from: string | null; effective_to: string | null; notes: string } | null) {
	slots.value = plan ? plan.slots.map((s) => ({ ...s, lessons: [...s.lessons] })) : []
	effectiveFrom.value = plan?.effective_from || todayIso()
	effectiveTo.value = plan?.effective_to || null
	notes.value = plan?.notes || ""
	dirty.value = false
}

const day = ref(weekdayOf(todayIso()))
const daySlots = computed(() => slots.value.filter((s) => s.day === day.value).sort((a, b) => a.from_time.localeCompare(b.from_time)))
const countFor = (d: string) => slots.value.filter((s) => s.day === d).length
const lessonTitle = computed(() => Object.fromEntries((data.value?.lessons ?? []).map((l) => [l.id, `L${l.lesson_no} ${l.title}`])))

// editor
const editing = ref<Slot | null>(null)
const editorOpen = ref(false)
function addSlot() {
	editing.value = null
	editorOpen.value = true
}
function editSlot(s: Slot) {
	editing.value = s
	editorOpen.value = true
}
function onSave(list: Slot[]) {
	if (editing.value) {
		const i = slots.value.indexOf(editing.value)
		slots.value.splice(i, 1, list[0]!)
	} else slots.value.push(...list)
	dirty.value = true
	editorOpen.value = false
}
function onRemove() {
	if (editing.value) slots.value = slots.value.filter((s) => s !== editing.value)
	dirty.value = true
	editorOpen.value = false
}

const saving = ref(false)
async function save() {
	if (!data.value) return
	saving.value = true
	try {
		const plan = await savePlan({
			batch: props.batch,
			plan: data.value.plan?.name,
			slots: slots.value,
			effective_from: effectiveFrom.value,
			effective_to: effectiveTo.value || null,
			notes: notes.value,
			is_active: 1,
		})
		data.value = { ...data.value, plan }
		reset(plan)
		toast.success("Weekly plan saved")
		void load()
	} catch (e) {
		toast.error(e)
	} finally {
		saving.value = false
	}
}

// copy day -> other days (local)
const copyDayOpen = ref(false)
const copyDays = ref<string[]>([])
function copyDayTo() {
	const src = daySlots.value
	for (const d of copyDays.value) {
		slots.value = slots.value.filter((s) => s.day !== d)
		slots.value.push(...src.map((s) => ({ ...s, id: undefined, day: d, lessons: [...s.lessons] })))
	}
	dirty.value = true
	copyDayOpen.value = false
	toast.success(`${day.value} copied to ${copyDays.value.length} day(s). Save to keep it.`)
	copyDays.value = []
}

// copy plan -> other batches (server)
const copyOpen = ref(false)
const copyTargets = ref<string[]>([])
const copyStaff = ref(false)
const copying = ref(false)
const sameStandard = computed(() => masters.batches.filter((b) => b.is_active && b.standard === data.value?.batch.standard && b.name !== props.batch))
async function doCopy() {
	if (!data.value?.plan) return
	if (!(await confirm.ask({ title: `Replace the plan of ${copyTargets.value.length} batch(es)?`, message: "Their current weekly slots will be replaced with this batch's slots.", confirmLabel: "Copy plan", tone: "danger" }))) return
	copying.value = true
	try {
		const r = await copyPlan(data.value.plan.name, copyTargets.value, copyStaff.value)
		toast.success(`Copied to ${r.copied_to.length} batch(es)`)
		copyOpen.value = false
		copyTargets.value = []
	} catch (e) {
		toast.error(e)
	} finally {
		copying.value = false
	}
}

// new version from a date
const versionOpen = ref(false)
const versionFrom = ref(addDays(todayIso(), 1))
async function doVersion() {
	if (!data.value?.plan) return
	try {
		const plan = await startNewVersion(data.value.plan.name, versionFrom.value)
		planName.value = plan.name
		versionOpen.value = false
		toast.success(`New plan starts ${shortDate(versionFrom.value)}`)
		await load()
	} catch (e) {
		toast.error(e)
	}
}
function pickVersion(name: string) {
	planName.value = name
	void load()
}

onBeforeRouteLeave(async () => (dirty.value ? confirm.ask({ title: "Leave without saving?", message: "Your changes to this week will be lost.", confirmLabel: "Leave", tone: "danger" }) : true))
const beforeUnload = (e: BeforeUnloadEvent) => {
	if (dirty.value) e.preventDefault()
}
window.addEventListener("beforeunload", beforeUnload)
onBeforeUnmount(() => window.removeEventListener("beforeunload", beforeUnload))
</script>

<template>
	<div class="space-y-5 pb-20">
		<div v-if="loading && !data" class="space-y-3">
			<SkeletonBlock class="h-24 rounded-panel" />
			<SkeletonBlock v-for="i in 3" :key="i" class="h-24 rounded-panel" />
		</div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<template v-else-if="data">
			<section class="panel p-5">
				<div class="flex flex-wrap items-start justify-between gap-3">
					<div>
						<p class="eyebrow">{{ data.batch.standard }}</p>
						<h1 class="flex flex-wrap items-center gap-2 text-2xl font-extrabold">{{ data.batch.batch_name }} <GenderTag :gender="data.batch.gender" /></h1>
						<p class="mt-1 text-xs text-ink-500">
							{{ data.plan ? `Plan ${data.plan.name}` : "No plan yet. Add classes and save." }} · {{ slots.length }} classes a week
						</p>
					</div>
					<div class="flex flex-wrap gap-2">
						<AppButton v-if="data.plan" variant="secondary" size="sm" @click="copyOpen = true"><Copy class="h-4 w-4" /> Copy to batches</AppButton>
						<AppButton v-if="data.plan" variant="secondary" size="sm" @click="versionOpen = true"><CalendarPlus class="h-4 w-4" /> New term plan</AppButton>
					</div>
				</div>
				<div class="mt-4 grid gap-3 sm:grid-cols-3">
					<div>
						<label class="label" for="eff-from">Runs from</label>
						<input id="eff-from" v-model="effectiveFrom" type="date" class="field" @input="dirty = true" />
					</div>
					<div>
						<label class="label" for="eff-to">Until (optional)</label>
						<input id="eff-to" v-model="effectiveTo" type="date" class="field" @input="dirty = true" />
					</div>
					<div v-if="data.history.length > 1">
						<label class="label" for="history">Other versions</label>
						<select id="history" class="field" :value="data.plan?.name" @change="pickVersion(($event.target as HTMLSelectElement).value)">
							<option v-for="h in data.history" :key="h.name" :value="h.name">{{ shortDate(h.effective_from) }} → {{ h.effective_to ? shortDate(h.effective_to) : "ongoing" }}</option>
						</select>
					</div>
				</div>
			</section>

			<div class="-mx-4 flex gap-1.5 overflow-x-auto px-4 pb-1 [scrollbar-width:none] sm:mx-0 sm:px-0">
				<button
					v-for="d in WEEKDAYS"
					:key="d"
					type="button"
					class="flex min-h-11 shrink-0 items-center gap-1.5 rounded-full px-4 text-xs font-bold ring-1 transition-colors"
					:class="day === d ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-600 ring-plum-100 hover:bg-plum-50'"
					@click="day = d"
				>
					{{ d.slice(0, 3) }}
					<span class="rounded-full px-1.5 text-2xs" :class="day === d ? 'bg-white/20' : 'bg-plum-50 text-plum-700'">{{ countFor(d) }}</span>
				</button>
			</div>

			<div class="flex items-center justify-between">
				<h2 class="text-lg font-extrabold">{{ day }}</h2>
				<div class="flex gap-2">
					<AppButton v-if="daySlots.length" variant="ghost" size="sm" @click="copyDayOpen = true"><Copy class="h-4 w-4" /> Copy day</AppButton>
					<AppButton size="sm" @click="addSlot"><Plus class="h-4 w-4" /> Add class</AppButton>
				</div>
			</div>

			<p v-if="!daySlots.length" class="panel p-8 text-center text-sm text-ink-500">No classes on {{ day }}. Tap <b>Add class</b> to plan one.</p>
			<ul v-else class="space-y-2.5">
				<li v-for="(s, i) in daySlots" :key="s.id || i">
					<button type="button" class="flex w-full gap-3 rounded-panel p-3.5 text-left ring-1 transition-transform hover:-translate-y-0.5" :class="toneFor(s.subject).card" @click="editSlot(s)">
						<div class="w-16 shrink-0">
							<p class="figure text-sm text-ink-800">{{ time12(s.from_time) }}</p>
							<p class="text-2xs text-ink-500">{{ duration(s.from_time, s.to_time) }}</p>
						</div>
						<div class="min-w-0 flex-1 space-y-1.5">
							<p class="flex flex-wrap items-center gap-2">
								<span class="text-base font-extrabold" :class="toneFor(s.subject).text">{{ s.subject }}</span>
								<span v-if="s.activity" class="chip bg-white/80 text-ink-700">{{ s.activity }}</span>
							</p>
							<p class="text-xs font-semibold" :class="s.staff ? 'text-ink-700' : 'text-rose-600'">{{ s.staff_name || "No teacher assigned" }}</p>
							<p v-if="s.lessons.length" class="text-2xs text-ink-600">{{ s.lessons.map((id) => lessonTitle[id] || id).join(", ") }}</p>
							<PortionLines :slot="s" compact />
						</div>
					</button>
				</li>
			</ul>

			<div>
				<label class="label" for="plan-notes">Notes for this plan</label>
				<textarea id="plan-notes" v-model="notes" rows="2" class="field" placeholder="e.g. Board exam revision weeks" @input="dirty = true" />
			</div>

			<!-- sticky save bar -->
			<div v-if="dirty" class="fixed inset-x-0 bottom-0 z-40 border-t border-plum-100 bg-white/95 px-4 py-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] backdrop-blur lg:left-64">
				<div class="mx-auto flex max-w-6xl items-center gap-3">
					<p class="flex-1 text-xs font-semibold text-ink-600">You have unsaved changes</p>
					<AppButton variant="secondary" size="sm" @click="reset(data.plan)">Discard</AppButton>
					<AppButton size="sm" :loading="saving" @click="save"><Save class="h-4 w-4" /> Save week</AppButton>
				</div>
			</div>
		</template>

		<SlotEditor :open="editorOpen" :slot="editing" :day="day" :lessons="data?.lessons ?? []" :standard="data?.batch.standard" @close="editorOpen = false" @save="onSave" @remove="onRemove" />

		<SheetDialog :open="copyDayOpen" :title="`Copy ${day} to…`" @close="copyDayOpen = false">
			<p class="mb-3 text-xs text-ink-500">The chosen days' classes are replaced with {{ day }}'s {{ daySlots.length }} classes.</p>
			<div class="grid grid-cols-2 gap-2">
				<label v-for="d in WEEKDAYS.filter((x) => x !== day)" :key="d" class="flex min-h-11 items-center gap-2 rounded-control px-3 ring-1 ring-plum-100">
					<input v-model="copyDays" type="checkbox" :value="d" class="h-4 w-4 accent-plum-600" /> <span class="text-sm font-semibold">{{ d }}</span>
				</label>
			</div>
			<template #footer>
				<AppButton variant="secondary" class="flex-1" @click="copyDayOpen = false">Cancel</AppButton>
				<AppButton class="flex-1" :disabled="!copyDays.length" @click="copyDayTo">Copy</AppButton>
			</template>
		</SheetDialog>

		<SheetDialog :open="copyOpen" title="Copy this week to other batches" @close="copyOpen = false">
			<p v-if="dirty" class="mb-3 rounded-control bg-amber-50 p-3 text-xs text-amber-800">Save your changes first: the saved plan is what gets copied.</p>
			<p v-if="!sameStandard.length" class="text-sm text-ink-500">No other batches in {{ data?.batch.standard }}.</p>
			<div class="space-y-2">
				<label v-for="b in sameStandard" :key="b.name" class="flex min-h-11 items-center gap-3 rounded-control px-3 ring-1 ring-plum-100">
					<input v-model="copyTargets" type="checkbox" :value="b.name" class="h-4 w-4 accent-plum-600" />
					<span class="flex-1 text-sm font-semibold">{{ b.batch_name }}</span>
					<GenderTag :gender="b.gender" />
				</label>
			</div>
			<label class="mt-4 flex items-start gap-2 text-xs text-ink-600">
				<input v-model="copyStaff" type="checkbox" class="mt-0.5 h-4 w-4 accent-plum-600" />
				<span>Copy the teachers too. Leave off if other batches have different teachers at the same time (a teacher can't be in two classes at once).</span>
			</label>
			<template #footer>
				<AppButton variant="secondary" class="flex-1" @click="copyOpen = false">Cancel</AppButton>
				<AppButton class="flex-1" :disabled="!copyTargets.length || dirty" :loading="copying" @click="doCopy">Copy</AppButton>
			</template>
		</SheetDialog>

		<SheetDialog :open="versionOpen" title="Start a new plan from a date" @close="versionOpen = false">
			<p class="mb-3 text-xs text-ink-500">The current plan ends the day before, and a copy starts on this date for you to edit. Past class records stay with the old plan.</p>
			<label class="label" for="ver-from">New plan starts on</label>
			<input id="ver-from" v-model="versionFrom" type="date" class="field" />
			<template #footer>
				<AppButton variant="secondary" class="flex-1" @click="versionOpen = false">Cancel</AppButton>
				<AppButton class="flex-1" :disabled="dirty" @click="doVersion">Start new plan</AppButton>
			</template>
		</SheetDialog>
	</div>
</template>
