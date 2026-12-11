<script setup lang="ts">
import { Check, ChevronDown } from "lucide-vue-next"
import { computed, ref } from "vue"

import { getProgressDetail, saveLessonProgress } from "@/api/sched"
import type { LessonWithState } from "@/api/types"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import ProgressBar from "@/components/ui/ProgressBar.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import StatusPill from "@/components/ui/StatusPill.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { shortDate, time12 } from "@/lib/format"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useToast } from "@/stores/toast"

const props = defineProps<{ batch: string; subject: string }>()
const toast = useToast()
const { data, loading, error, load } = useLoad(() => getProgressDetail(props.batch, props.subject))
const tone = computed(() => toneFor(props.subject))
const filter = ref("pending")
const open = ref<string | null>(null)
const busy = ref<string | null>(null)

const lessons = computed(() => {
	const all = data.value?.lessons ?? []
	if (filter.value === "pending") return all.filter((l) => l.status !== "Completed")
	if (filter.value === "done") return all.filter((l) => l.status === "Completed")
	return all
})

async function update(l: LessonWithState, done: string[], whole?: boolean) {
	if (!data.value) return
	busy.value = l.id
	try {
		const fresh = await saveLessonProgress(props.batch, l.id, done, whole)
		Object.assign(l, fresh)
		await load()
	} catch (e) {
		toast.error(e)
	} finally {
		busy.value = null
	}
}
function togglePortion(l: LessonWithState, id: string) {
	const set = new Set(l.done_portions)
	if (set.has(id)) set.delete(id)
	else set.add(id)
	void update(l, [...set])
}
function toggleWhole(l: LessonWithState) {
	if (l.portions.length) void update(l, l.status === "Completed" ? [] : l.portions.map((p) => p.id))
	else void update(l, [], l.status !== "Completed")
}
</script>

<template>
	<div class="space-y-5">
		<div v-if="loading && !data" class="space-y-3">
			<SkeletonBlock class="h-32 rounded-panel" />
			<SkeletonBlock v-for="i in 4" :key="i" class="h-16 rounded-panel" />
		</div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<template v-else-if="data">
			<section class="rounded-panel p-5 ring-1" :class="tone.card">
				<p class="eyebrow">{{ data.batch.standard }}</p>
				<h1 class="text-2xl font-extrabold" :class="tone.text">{{ subject }}</h1>
				<p class="mt-1 flex items-center gap-2 text-sm font-semibold text-ink-700">{{ data.batch.batch_title }} <GenderTag :gender="data.batch.gender" /></p>
				<div class="mt-4 grid grid-cols-3 gap-2 text-center">
					<div class="rounded-control bg-white/80 p-2.5">
						<p class="figure text-xl text-emerald-700">{{ data.summary.lessons_completed }}</p>
						<p class="text-2xs text-ink-500">lessons done</p>
					</div>
					<div class="rounded-control bg-white/80 p-2.5">
						<p class="figure text-xl text-amber-700">{{ data.summary.lessons_pending }}</p>
						<p class="text-2xs text-ink-500">lessons pending</p>
					</div>
					<div class="rounded-control bg-white/80 p-2.5">
						<p class="figure text-xl text-plum-700">{{ data.summary.portions_pending }}</p>
						<p class="text-2xs text-ink-500">portions pending</p>
					</div>
				</div>
				<div class="mt-4">
					<div class="mb-1 flex justify-between text-2xs font-semibold text-ink-600">
						<span>{{ data.summary.portions_done }} of {{ data.summary.portions_total }} portions</span><span>{{ data.summary.percent }}%</span>
					</div>
					<ProgressBar :value="data.summary.percent" :tone="tone.bar" />
				</div>
			</section>

			<div class="flex flex-wrap items-center justify-between gap-2">
				<TabBar
					v-model="filter"
					:tabs="[
						{ key: 'pending', label: 'Pending', count: data.summary.lessons_pending },
						{ key: 'done', label: 'Completed', count: data.summary.lessons_completed },
						{ key: 'all', label: 'All', count: data.summary.lessons_total },
					]"
				/>
				<p v-if="data.can_edit" class="text-2xs text-ink-500">Tap a portion to mark it done or undo it.</p>
			</div>

			<div v-if="!data.lessons.length" class="panel">
				<EmptyState title="No lessons yet" :body="`The syllabus for ${subject} (${data.batch.standard}) hasn't been added.`" />
			</div>
			<p v-else-if="!lessons.length" class="panel p-6 text-center text-sm text-ink-500">
				{{ filter === "pending" ? "All lessons are complete. 🎉" : "No completed lessons yet." }}
			</p>
			<ul v-else class="space-y-2">
				<li v-for="l in lessons" :key="l.id" class="panel overflow-hidden" :aria-busy="busy === l.id">
					<button type="button" class="flex w-full items-center gap-3 p-4 text-left" :aria-expanded="open === l.id" @click="open = open === l.id ? null : l.id">
						<span
							class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-bold"
							:class="l.status === 'Completed' ? 'bg-emerald-500 text-white' : l.status === 'In Progress' ? 'bg-amber-100 text-amber-800' : 'bg-plum-50 text-plum-700'"
						>
							<Check v-if="l.status === 'Completed'" class="h-4 w-4" /><template v-else>{{ l.lesson_no }}</template>
						</span>
						<div class="min-w-0 flex-1">
							<p class="text-sm font-bold text-ink-800">L{{ l.lesson_no }} · {{ l.title }}</p>
							<p class="text-2xs text-ink-500">
								<template v-if="l.portions_total">{{ l.portions_done }}/{{ l.portions_total }} portions</template>
								<template v-else>No portions listed</template>
								<template v-if="l.completed_on"> · done {{ shortDate(l.completed_on) }}</template>
							</p>
						</div>
						<StatusPill :status="l.status" />
						<ChevronDown class="h-4 w-4 text-ink-400 transition-transform" :class="open === l.id && 'rotate-180'" />
					</button>
					<div v-if="open === l.id" class="border-t border-plum-50 bg-plum-50/40 px-4 py-3">
						<div v-if="l.portions.length" class="flex flex-wrap gap-1.5">
							<component
								:is="data.can_edit ? 'button' : 'span'"
								v-for="p in l.portions"
								:key="p.id"
								type="button"
								class="chip min-h-8 ring-1"
								:class="l.done_portions.includes(p.id) ? 'bg-emerald-500 text-white ring-emerald-500' : 'bg-white text-ink-700 ring-plum-200'"
								:disabled="busy === l.id"
								@click="data.can_edit && togglePortion(l, p.id)"
							>
								<Check v-if="l.done_portions.includes(p.id)" class="h-3 w-3" />{{ p.title }}
							</component>
						</div>
						<button v-if="data.can_edit" type="button" class="mt-3 text-xs font-bold text-plum-600 hover:underline" :disabled="busy === l.id" @click="toggleWhole(l)">
							{{ l.status === "Completed" ? "Mark lesson as not complete" : "Mark whole lesson complete" }}
						</button>
					</div>
				</li>
			</ul>

			<section v-if="data.recent_logs.length">
				<h2 class="mb-2 text-sm font-bold text-ink-700">Recent classes</h2>
				<ul class="panel divide-y divide-plum-50">
					<li v-for="r in data.recent_logs" :key="r.name" class="flex gap-3 p-3.5">
						<div class="w-20 shrink-0">
							<p class="text-xs font-bold text-ink-800">{{ shortDate(r.date) }}</p>
							<p class="text-2xs text-ink-400">{{ time12(r.from_time) }}</p>
						</div>
						<div class="min-w-0 flex-1">
							<div class="flex flex-wrap items-center gap-2">
								<StatusPill :status="r.status" /><span class="text-2xs text-ink-500">{{ r.staff_name }}</span>
							</div>
							<p v-if="r.covered_summary" class="mt-1 whitespace-pre-line text-xs text-ink-700">{{ r.covered_summary }}</p>
							<p v-if="r.remarks" class="mt-0.5 text-xs italic text-ink-500">{{ r.remarks }}</p>
						</div>
					</li>
				</ul>
			</section>
		</template>
	</div>
</template>
