<script setup lang="ts">
import { RefreshCw } from "lucide-vue-next"
import { computed, ref } from "vue"

import { refreshMasters } from "@/api/sched"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { toneByColor } from "@/lib/subjects"
import { useMasters } from "@/stores/masters"
import { useToast } from "@/stores/toast"

/** Standards, batches and subjects as BB Academy has them. Read-only: edit them on the tuition site. */
const masters = useMasters()
const toast = useToast()
const tab = ref<string>("batch")

const batchesByStandard = computed(() =>
	masters.standards.map((s) => ({ standard: s, batches: masters.batches.filter((b) => b.standard === s.name) })),
)
const subjectByName = computed(() => new Map(masters.subjects.map((s) => [s.name, s])))

const refreshing = ref(false)
async function refresh() {
	refreshing.value = true
	try {
		await refreshMasters()
		await masters.load(true)
		toast.success("Reloaded from BB Academy")
	} catch (e) {
		toast.error(e)
	} finally {
		refreshing.value = false
	}
}
</script>

<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<p class="eyebrow">BB Academy</p>
				<h1 class="text-2xl font-extrabold">Standards, batches &amp; subjects</h1>
				<p class="mt-1 text-sm text-ink-500">
					Read live from BB Academy: change them there. A batch appears here once it has active students.
				</p>
			</div>
			<AppButton size="sm" variant="secondary" :loading="refreshing" @click="refresh"><RefreshCw class="h-4 w-4" /> Reload</AppButton>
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
			<div v-if="!masters.batches.length" class="panel">
				<EmptyState title="No batches" body="Batches come from the active students' standard, batch and gender in BB Academy." />
			</div>
			<section v-for="g in batchesByStandard" :key="g.standard.name">
				<h2 class="mb-2 text-sm font-bold text-ink-700">{{ g.standard.name }}</h2>
				<p v-if="!g.batches.length" class="panel p-4 text-xs text-ink-400">No students in a batch yet.</p>
				<ul v-else class="panel divide-y divide-plum-50">
					<li v-for="b in g.batches" :key="b.name" class="flex min-h-14 items-center gap-3 px-4">
						<span class="flex-1 text-sm font-semibold text-ink-800">Batch {{ b.batch_name }}</span>
						<span class="text-2xs text-ink-400">{{ b.students }} students</span>
						<GenderTag :gender="b.gender" />
					</li>
				</ul>
			</section>
		</template>

		<!-- standards -->
		<template v-else-if="tab === 'standard'">
			<ul class="panel divide-y divide-plum-50">
				<li v-if="!masters.standards.length" class="p-4 text-xs text-ink-400">No active standards in BB Academy.</li>
				<li v-for="s in masters.standards" :key="s.name" class="space-y-2 px-4 py-3">
					<div class="flex items-center gap-3">
						<span class="flex-1 text-sm font-semibold text-ink-800">{{ s.standard_name }}</span>
						<span class="text-2xs text-ink-400">{{ s.subjects.length }} subjects · {{ masters.batches.filter((b) => b.standard === s.name).length }} batches</span>
					</div>
					<div class="flex flex-wrap gap-1">
						<span
							v-for="name in s.subjects"
							:key="name"
							class="chip"
							:class="toneByColor(subjectByName.get(name)?.color ?? 'slate').chip"
						>
							{{ name }}
						</span>
					</div>
				</li>
			</ul>
		</template>

		<!-- subjects -->
		<template v-else>
			<div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
				<div v-for="s in masters.subjects" :key="s.name" class="flex min-h-14 items-center gap-3 rounded-panel px-4 ring-1" :class="toneByColor(s.color).card">
					<span class="h-3 w-3 rounded-full" :class="toneByColor(s.color).dot" />
					<span class="flex-1 text-sm font-bold" :class="toneByColor(s.color).text">{{ s.subject_name }}</span>
					<span class="text-2xs text-ink-500">{{ s.short_name }}</span>
				</div>
			</div>
		</template>
	</div>
</template>
