<script setup lang="ts">
import { Pencil, Plus, Trash2 } from "lucide-vue-next"
import { computed, ref } from "vue"

import { deleteMaster, saveBatch, saveStandard, saveSubject } from "@/api/sched"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import SheetDialog from "@/components/ui/SheetDialog.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { toneByColor } from "@/lib/subjects"
import { useConfirm } from "@/stores/confirm"
import { useMasters } from "@/stores/masters"
import { useToast } from "@/stores/toast"

type Kind = "batch" | "standard" | "subject"
const masters = useMasters()
const toast = useToast()
const confirm = useConfirm()
const tab = ref<string>("batch")

const open = ref(false)
const kind = ref<Kind>("batch")
const form = ref<Record<string, string | number | null>>({})
const saving = ref(false)

const batchesByStandard = computed(() =>
	masters.standards.map((s) => ({ standard: s, batches: masters.batches.filter((b) => b.standard === s.name) })),
)

function edit(k: Kind, row?: Record<string, unknown>) {
	kind.value = k
	if (k === "batch")
		form.value = row ? { ...(row as object) } as Record<string, string | number | null> : { standard: masters.activeStandards[0]?.name ?? "", batch_name: "", gender: "Girls", sort_order: 0, is_active: 1 }
	else if (k === "standard") form.value = row ? { ...(row as object) } as Record<string, string | number | null> : { standard_name: "", sort_order: masters.standards.length + 1, is_active: 1 }
	else form.value = row ? { ...(row as object) } as Record<string, string | number | null> : { subject_name: "", short_name: "", color: "indigo", sort_order: masters.subjects.length + 1, is_active: 1 }
	open.value = true
}

async function save() {
	saving.value = true
	try {
		const f = { ...form.value }
		if (kind.value === "batch") await saveBatch({ name: f.name, standard: f.standard, batch_name: f.batch_name, gender: f.gender, sort_order: f.sort_order, is_active: f.is_active })
		else if (kind.value === "standard") await saveStandard({ name: f.name, standard_name: f.standard_name, sort_order: f.sort_order, is_active: f.is_active })
		else await saveSubject({ name: f.name, subject_name: f.subject_name, short_name: f.short_name, color: f.color, sort_order: f.sort_order, is_active: f.is_active })
		await masters.load(true)
		toast.success("Saved")
		open.value = false
	} catch (e) {
		toast.error(e)
	} finally {
		saving.value = false
	}
}

async function remove() {
	const doctype = { batch: "School Batch", standard: "School Standard", subject: "School Subject" }[kind.value]
	if (!form.value.name) return
	if (!(await confirm.ask({ title: "Delete this?", message: "If it is already used you will be asked to make it inactive instead.", confirmLabel: "Delete", tone: "danger" }))) return
	try {
		await deleteMaster(doctype, String(form.value.name))
		await masters.load(true)
		toast.success("Deleted")
		open.value = false
	} catch (e) {
		toast.error(e)
	}
}
const TITLES = { batch: "batch", standard: "standard", subject: "subject" }
</script>

<template>
	<div class="space-y-5">
		<div>
			<p class="eyebrow">Setup</p>
			<h1 class="text-2xl font-extrabold">Standards, batches &amp; subjects</h1>
			<p class="mt-1 text-sm text-ink-500">Set these up once. Then plan each batch's week under Weekly planner.</p>
		</div>
		<TabBar
			v-model="tab"
			:tabs="[
				{ key: 'batch', label: 'Batches', count: masters.batches.length },
				{ key: 'standard', label: 'Standards', count: masters.standards.length },
				{ key: 'subject', label: 'Subjects', count: masters.subjects.length },
			]"
		/>

		<!-- batches -->
		<template v-if="tab === 'batch'">
			<div class="flex justify-end"><AppButton size="sm" :disabled="!masters.standards.length" @click="edit('batch')"><Plus class="h-4 w-4" /> Add batch</AppButton></div>
			<div v-if="!masters.standards.length" class="panel">
				<EmptyState title="Add a standard first" body="Batches belong to a standard, e.g. 10th Std.">
					<AppButton size="sm" @click="tab = 'standard'">Go to Standards</AppButton>
				</EmptyState>
			</div>
			<section v-for="g in batchesByStandard" :key="g.standard.name">
				<h2 class="mb-2 text-sm font-bold text-ink-700">{{ g.standard.name }}</h2>
				<p v-if="!g.batches.length" class="panel p-4 text-xs text-ink-400">No batches yet.</p>
				<ul v-else class="panel divide-y divide-plum-50">
					<li v-for="b in g.batches" :key="b.name">
						<button type="button" class="flex min-h-14 w-full items-center gap-3 px-4 text-left hover:bg-plum-50" @click="edit('batch', b)">
							<span class="flex-1 text-sm font-semibold" :class="b.is_active ? 'text-ink-800' : 'text-ink-400 line-through'">{{ b.batch_name }}</span>
							<GenderTag :gender="b.gender" />
							<Pencil class="h-4 w-4 text-ink-400" />
						</button>
					</li>
				</ul>
			</section>
		</template>

		<!-- standards -->
		<template v-else-if="tab === 'standard'">
			<div class="flex justify-end"><AppButton size="sm" @click="edit('standard')"><Plus class="h-4 w-4" /> Add standard</AppButton></div>
			<ul class="panel divide-y divide-plum-50">
				<li v-if="!masters.standards.length" class="p-4 text-xs text-ink-400">No standards yet, e.g. 9th Std, 10th Std, 12th Std.</li>
				<li v-for="s in masters.standards" :key="s.name">
					<button type="button" class="flex min-h-14 w-full items-center gap-3 px-4 text-left hover:bg-plum-50" @click="edit('standard', s)">
						<span class="flex-1 text-sm font-semibold" :class="s.is_active ? 'text-ink-800' : 'text-ink-400 line-through'">{{ s.standard_name }}</span>
						<span class="text-2xs text-ink-400">{{ masters.batches.filter((b) => b.standard === s.name).length }} batches</span>
						<Pencil class="h-4 w-4 text-ink-400" />
					</button>
				</li>
			</ul>
		</template>

		<!-- subjects -->
		<template v-else>
			<div class="flex justify-end"><AppButton size="sm" @click="edit('subject')"><Plus class="h-4 w-4" /> Add subject</AppButton></div>
			<div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
				<button v-for="s in masters.subjects" :key="s.name" type="button" class="flex min-h-14 items-center gap-3 rounded-panel px-4 text-left ring-1" :class="toneByColor(s.color).card" @click="edit('subject', s)">
					<span class="h-3 w-3 rounded-full" :class="toneByColor(s.color).dot" />
					<span class="flex-1 text-sm font-bold" :class="[toneByColor(s.color).text, !s.is_active && 'line-through opacity-60']">{{ s.subject_name }}</span>
					<span class="text-2xs text-ink-500">{{ s.short_name }}</span>
				</button>
			</div>
		</template>

		<SheetDialog :open="open" :title="`${form.name ? 'Edit' : 'Add'} ${TITLES[kind]}`" @close="open = false">
			<form class="space-y-4" novalidate @submit.prevent="save">
				<template v-if="kind === 'batch'">
					<div>
						<label class="label" for="b-std">Standard</label>
						<select id="b-std" v-model="form.standard" class="field">
							<option v-for="s in masters.standards" :key="s.name" :value="s.name">{{ s.name }}</option>
						</select>
					</div>
					<div>
						<label class="label" for="b-name">Batch name</label>
						<input id="b-name" v-model="form.batch_name" class="field" placeholder="e.g. Batch 1, Batch 3 & 4" />
					</div>
					<div>
						<p class="label">Gender</p>
						<div class="grid grid-cols-3 gap-1.5">
							<button
								v-for="g in masters.data?.genders ?? []"
								:key="g"
								type="button"
								class="min-h-11 rounded-control text-sm font-bold ring-1"
								:class="form.gender === g ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-600 ring-plum-100'"
								@click="form.gender = g"
							>
								{{ g }}
							</button>
						</div>
					</div>
				</template>
				<template v-else-if="kind === 'standard'">
					<div>
						<label class="label" for="s-name">Standard</label>
						<input id="s-name" v-model="form.standard_name" class="field" placeholder="e.g. 10th Std" />
					</div>
				</template>
				<template v-else>
					<div class="grid grid-cols-[1fr,7rem] gap-3">
						<div>
							<label class="label" for="sub-name">Subject</label>
							<input id="sub-name" v-model="form.subject_name" class="field" placeholder="e.g. Maths" />
						</div>
						<div>
							<label class="label" for="sub-short">Short</label>
							<input id="sub-short" v-model="form.short_name" class="field" placeholder="MAT" />
						</div>
					</div>
					<div>
						<p class="label">Colour on the chart</p>
						<div class="flex flex-wrap gap-2">
							<button
								v-for="c in masters.data?.colors ?? []"
								:key="c"
								type="button"
								class="h-9 w-9 rounded-full ring-2 ring-offset-2"
								:class="[toneByColor(c).dot, form.color === c ? 'ring-plum-600' : 'ring-transparent']"
								:aria-label="c"
								:aria-pressed="form.color === c"
								@click="form.color = c"
							/>
						</div>
					</div>
				</template>
				<div class="grid grid-cols-2 gap-3">
					<div>
						<label class="label" for="m-sort">Order</label>
						<input id="m-sort" v-model.number="form.sort_order" type="number" class="field" />
					</div>
					<label class="flex items-end gap-2 pb-3 text-sm font-semibold text-ink-700">
						<input v-model="form.is_active" type="checkbox" :true-value="1" :false-value="0" class="h-4 w-4 accent-plum-600" /> Active
					</label>
				</div>
				<button type="submit" class="hidden" />
			</form>
			<template #footer>
				<AppButton v-if="form.name" variant="quiet-danger" @click="remove"><Trash2 class="h-4 w-4" /></AppButton>
				<AppButton variant="secondary" class="flex-1" @click="open = false">Cancel</AppButton>
				<AppButton class="flex-1" :loading="saving" @click="save">Save</AppButton>
			</template>
		</SheetDialog>
	</div>
</template>
