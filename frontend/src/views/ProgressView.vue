<script setup lang="ts">
import { BookOpen, ChevronRight } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { getProgressOverview } from "@/api/sched"
import type { ProgressCard } from "@/api/types"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import ProgressRing from "@/components/ui/ProgressRing.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useMasters } from "@/stores/masters"
import { useSession } from "@/stores/session"

const session = useSession()
const masters = useMasters()
const scope = ref<"mine" | "all">(session.isTeacher ? "mine" : "all")
const standard = ref("")
const subject = ref("")
const { data, loading, error, load } = useLoad(() => getProgressOverview(scope.value, standard.value || undefined))
watch([scope, standard], () => void load())

const cards = computed(() => (data.value?.cards ?? []).filter((c) => !subject.value || c.subject === subject.value))
const groups = computed(() => {
	const map = new Map<string, { title: string; gender: string; cards: ProgressCard[] }>()
	for (const c of cards.value) {
		if (!map.has(c.batch)) map.set(c.batch, { title: c.batch_title, gender: c.gender, cards: [] })
		map.get(c.batch)!.cards.push(c)
	}
	return [...map.values()]
})
const totals = computed(() => ({
	lessons: cards.value.reduce((n, c) => n + c.lessons_pending, 0),
	portions: cards.value.reduce((n, c) => n + c.portions_pending, 0),
}))
const subjectsInView = computed(() => [...new Set((data.value?.cards ?? []).map((c) => c.subject))])
</script>

<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<p class="eyebrow">Syllabus</p>
				<h1 class="text-2xl font-extrabold">What's done, what's pending</h1>
				<p v-if="data" class="mt-1 text-sm text-ink-500">
					<b class="text-ink-800">{{ totals.lessons }}</b> lessons and <b class="text-ink-800">{{ totals.portions }}</b> portions pending
				</p>
			</div>
			<TabBar
				v-if="session.isManager && session.isTeacher"
				:model-value="scope"
				@update:model-value="(v: string) => (scope = v as 'mine' | 'all')"
				:tabs="[
					{ key: 'mine', label: 'My subjects' },
					{ key: 'all', label: 'All batches' },
				]"
			/>
		</div>

		<div class="flex flex-wrap gap-2">
			<select v-if="scope === 'all'" v-model="standard" class="field w-auto" aria-label="Standard">
				<option value="">All standards</option>
				<option v-for="s in masters.activeStandards" :key="s.name" :value="s.name">{{ s.name }}</option>
			</select>
			<select v-if="subjectsInView.length > 1" v-model="subject" class="field w-auto" aria-label="Subject">
				<option value="">All subjects</option>
				<option v-for="s in subjectsInView" :key="s" :value="s">{{ s }}</option>
			</select>
		</div>

		<div v-if="loading && !data" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
			<SkeletonBlock v-for="i in 6" :key="i" class="h-32 rounded-panel" />
		</div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<div v-else-if="data && !cards.length" class="panel">
			<EmptyState
				title="Nothing to track yet"
				:body="scope === 'mine' ? 'You will see your subjects here once you are assigned classes in a weekly plan and the syllabus is added.' : 'Add batches and the syllabus for each subject to start tracking.'"
			>
				<BookOpen class="mx-auto h-6 w-6 text-plum-400" />
			</EmptyState>
		</div>
		<div v-else class="space-y-6">
			<section v-for="g in groups" :key="g.title">
				<h2 class="mb-2 flex items-center gap-2 text-sm font-bold text-ink-700">{{ g.title }} <GenderTag :gender="g.gender" /></h2>
				<div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
					<RouterLink
						v-for="c in g.cards"
						:key="c.subject"
						:to="`/progress/${encodeURIComponent(c.batch)}/${encodeURIComponent(c.subject)}`"
						class="group flex items-center gap-4 rounded-panel p-4 ring-1 transition-transform hover:-translate-y-0.5 hover:shadow-card"
						:class="toneFor(c.subject).card"
					>
						<ProgressRing :value="c.percent" />
						<div class="min-w-0 flex-1">
							<p class="text-base font-extrabold" :class="toneFor(c.subject).text">{{ c.subject }}</p>
							<p class="text-xs text-ink-600">
								<b>{{ c.lessons_completed }}</b>/{{ c.lessons_total }} lessons done · <b>{{ c.portions_pending }}</b> portions pending
							</p>
							<p v-if="c.next_lesson" class="mt-1 truncate text-2xs font-semibold text-ink-500">Next: L{{ c.next_lesson.lesson_no }} {{ c.next_lesson.title }}</p>
							<p v-else-if="c.lessons_total" class="mt-1 text-2xs font-bold text-emerald-700">Syllabus complete</p>
							<p v-else class="mt-1 text-2xs text-ink-400">No lessons added yet</p>
						</div>
						<ChevronRight class="h-4 w-4 text-ink-400 group-hover:text-ink-600" />
					</RouterLink>
				</div>
			</section>
		</div>
	</div>
</template>
