<script setup lang="ts">
import { ClipboardPaste, Pencil, Plus, Trash2, X } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { bulkAddLessons, deleteMaster, getLessons, saveLesson } from "@/api/sched"
import type { Lesson } from "@/api/types"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import SheetDialog from "@/components/ui/SheetDialog.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useConfirm } from "@/stores/confirm"
import { useMasters } from "@/stores/masters"
import { useToast } from "@/stores/toast"

const masters = useMasters()
const toast = useToast()
const confirm = useConfirm()
const standard = ref(masters.activeStandards[0]?.name ?? "")
const subject = ref(masters.activeSubjects[0]?.name ?? "")
const { data, loading, error, load } = useLoad(() => (standard.value && subject.value ? getLessons(standard.value, subject.value) : Promise.resolve([] as Lesson[])))
watch([standard, subject], () => void load())
const totalPortions = computed(() => (data.value ?? []).reduce((n, l) => n + l.portions.length, 0))

// single lesson editor
const open = ref(false)
const form = ref<{ name?: string; lesson_no: number; title: string; portions: { id?: string; title: string }[] }>({ lesson_no: 1, title: "", portions: [] })
const newPortion = ref("")
const saving = ref(false)
function edit(l?: Lesson) {
	form.value = l
		? { name: l.id, lesson_no: l.lesson_no, title: l.title, portions: l.portions.map((p) => ({ ...p })) }
		: { lesson_no: Math.max(0, ...(data.value ?? []).map((x) => x.lesson_no)) + 1, title: "", portions: [] }
	newPortion.value = ""
	open.value = true
}
function addPortion() {
	for (const t of newPortion.value.split(/[,;\n]/)) if (t.trim()) form.value.portions.push({ title: t.trim() })
	newPortion.value = ""
}
async function save() {
	addPortion()
	saving.value = true
	try {
		await saveLesson({ ...form.value, standard: standard.value, subject: subject.value })
		toast.success("Lesson saved")
		open.value = false
		await load()
	} catch (e) {
		toast.error(e)
	} finally {
		saving.value = false
	}
}
async function remove() {
	if (!form.value.name) return
	if (!(await confirm.ask({ title: "Delete this lesson?", confirmLabel: "Delete", tone: "danger" }))) return
	try {
		await deleteMaster("Syllabus Lesson", form.value.name)
		open.value = false
		await load()
	} catch (e) {
		toast.error(e)
	}
}

// paste many
const bulkOpen = ref(false)
const bulkText = ref("")
async function bulk() {
	saving.value = true
	try {
		data.value = await bulkAddLessons(standard.value, subject.value, bulkText.value)
		toast.success("Lessons added")
		bulkOpen.value = false
		bulkText.value = ""
	} catch (e) {
		toast.error(e)
	} finally {
		saving.value = false
	}
}
</script>

<template>
	<div class="space-y-5">
		<div>
			<p class="eyebrow">Syllabus</p>
			<h1 class="text-2xl font-extrabold">Lessons &amp; portions</h1>
			<p class="mt-1 text-sm text-ink-500">Teachers tick these portions off as they finish them; whatever is left shows as pending.</p>
		</div>

		<div class="flex flex-wrap gap-2">
			<select v-model="standard" class="field w-auto" aria-label="Standard">
				<option v-for="s in masters.activeStandards" :key="s.name" :value="s.name">{{ s.name }}</option>
			</select>
			<div class="flex flex-wrap gap-1.5">
				<button
					v-for="s in masters.activeSubjects"
					:key="s.name"
					type="button"
					class="chip min-h-10 px-3.5 text-xs ring-1"
					:class="subject === s.name ? 'bg-plum-600 text-white ring-plum-600' : [toneFor(s.name).chip, 'ring-transparent']"
					@click="subject = s.name"
				>
					{{ s.subject_name }}
				</button>
			</div>
		</div>

		<div v-if="!standard || !subject" class="panel">
			<EmptyState title="Add a standard and subjects first">
				<RouterLink to="/setup" class="font-semibold text-plum-600 hover:underline">Open setup</RouterLink>
			</EmptyState>
		</div>
		<template v-else>
			<div class="flex flex-wrap items-center justify-between gap-2">
				<p class="text-sm text-ink-600"><b>{{ data?.length ?? 0 }}</b> lessons · <b>{{ totalPortions }}</b> portions</p>
				<div class="flex gap-2">
					<AppButton variant="secondary" size="sm" @click="bulkOpen = true"><ClipboardPaste class="h-4 w-4" /> Paste list</AppButton>
					<AppButton size="sm" @click="edit()"><Plus class="h-4 w-4" /> Add lesson</AppButton>
				</div>
			</div>
			<div v-if="loading && !data" class="space-y-2"><SkeletonBlock v-for="i in 4" :key="i" class="h-16 rounded-panel" /></div>
			<ErrorState v-else-if="error" :message="error" @retry="load" />
			<div v-else-if="!data?.length" class="panel">
				<EmptyState :title="`No ${subject} lessons for ${standard}`" body="Add them one by one, or paste the whole chapter list at once." />
			</div>
			<ul v-else class="space-y-2">
				<li v-for="l in data" :key="l.id">
					<button type="button" class="panel flex w-full items-start gap-3 p-4 text-left hover:ring-plum-300" @click="edit(l)">
						<span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold" :class="toneFor(subject).chip">{{ l.lesson_no }}</span>
						<div class="min-w-0 flex-1">
							<p class="text-sm font-bold text-ink-800">{{ l.title }}</p>
							<div v-if="l.portions.length" class="mt-1.5 flex flex-wrap gap-1">
								<span v-for="p in l.portions" :key="p.id" class="chip bg-plum-50 text-ink-600">{{ p.title }}</span>
							</div>
							<p v-else class="mt-0.5 text-2xs text-ink-400">No portions: tracked as a whole lesson</p>
						</div>
						<Pencil class="h-4 w-4 text-ink-400" />
					</button>
				</li>
			</ul>
		</template>

		<SheetDialog :open="open" :title="form.name ? 'Edit lesson' : `Add ${subject} lesson`" @close="open = false">
			<form class="space-y-4" novalidate @submit.prevent="save">
				<div class="grid grid-cols-[5rem,1fr] gap-3">
					<div>
						<label class="label" for="l-no">No.</label>
						<input id="l-no" v-model.number="form.lesson_no" type="number" min="1" class="field" />
					</div>
					<div>
						<label class="label" for="l-title">Lesson / chapter</label>
						<input id="l-title" v-model="form.title" class="field" placeholder="e.g. Squareroot, Matrices" />
					</div>
				</div>
				<div>
					<p class="label">Portions <span class="font-normal text-ink-400">(exercises, sections, line ranges)</span></p>
					<ul class="space-y-1.5">
						<li v-for="(p, i) in form.portions" :key="p.id || i" class="flex items-center gap-2">
							<input v-model="p.title" class="field" :aria-label="`Portion ${i + 1}`" />
							<button type="button" class="rounded-control p-2 text-ink-400 hover:bg-rose-50 hover:text-rose-600" aria-label="Remove portion" @click="form.portions.splice(i, 1)"><X class="h-4 w-4" /></button>
						</li>
					</ul>
					<div class="mt-2 flex gap-2">
						<input v-model="newPortion" class="field" placeholder="e.g. Ex 3.1, Ex 3.2, Example sums" @keydown.enter.prevent="addPortion" />
						<AppButton variant="secondary" @click="addPortion"><Plus class="h-4 w-4" /></AppButton>
					</div>
					<p class="mt-1 text-2xs text-ink-400">Separate several with commas.</p>
				</div>
				<button type="submit" class="hidden" />
			</form>
			<template #footer>
				<AppButton v-if="form.name" variant="quiet-danger" @click="remove"><Trash2 class="h-4 w-4" /></AppButton>
				<AppButton variant="secondary" class="flex-1" @click="open = false">Cancel</AppButton>
				<AppButton class="flex-1" :loading="saving" @click="save">Save</AppButton>
			</template>
		</SheetDialog>

		<SheetDialog :open="bulkOpen" :title="`Paste ${subject} lessons`" @close="bulkOpen = false">
			<p class="mb-2 text-xs text-ink-500">One lesson per line. Put portions after a <b>|</b>, separated by commas.</p>
			<pre class="mb-3 overflow-x-auto rounded-control bg-plum-50 p-3 text-2xs text-ink-700">1. Relations and Functions | Ex 1.1, Ex 1.2, Example sums
2. Numbers and Sequences | Ex 2.1, Ex 2.2
3. Algebra</pre>
			<textarea v-model="bulkText" rows="8" class="field font-mono text-xs" aria-label="Lessons" />
			<template #footer>
				<AppButton variant="secondary" class="flex-1" @click="bulkOpen = false">Cancel</AppButton>
				<AppButton class="flex-1" :loading="saving" :disabled="!bulkText.trim()" @click="bulk">Add lessons</AppButton>
			</template>
		</SheetDialog>
	</div>
</template>
