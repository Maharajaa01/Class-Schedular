<script setup lang="ts">
import { computed, ref, watch } from "vue"

import { getOverviewDay } from "@/api/sched"
import DateStrip from "@/components/schedule/DateStrip.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import StatusPill from "@/components/ui/StatusPill.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { longDate, nowMinutes, time12, todayIso, toMinutes } from "@/lib/format"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useMasters } from "@/stores/masters"

const masters = useMasters()
const date = ref(todayIso())
const standard = ref("")
const filter = ref("all")
const { data, loading, error, load } = useLoad(() => getOverviewDay(date.value, standard.value || undefined))
watch([date, standard], () => void load())

function state(s: { log: { status: string } | null; to_time: string }) {
	if (s.log) return s.log.status
	if (!data.value) return ""
	const ended = data.value.date < todayIso() || (data.value.is_today && toMinutes(s.to_time) <= nowMinutes())
	return ended ? "Not Marked" : ""
}
const slots = computed(() => {
	const all = data.value?.slots ?? []
	if (filter.value === "unmarked") return all.filter((s) => state(s) === "Not Marked")
	if (filter.value === "unassigned") return all.filter((s) => !s.staff)
	return all
})
const c = computed(() => data.value?.counts ?? {})
const overdue = computed(() => (data.value?.slots ?? []).filter((s) => state(s) === "Not Marked").length)
</script>

<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<p class="eyebrow">Daily overview</p>
				<h1 class="text-2xl font-extrabold">{{ longDate(date) }}</h1>
			</div>
			<select v-model="standard" class="field w-auto" aria-label="Standard">
				<option value="">All standards</option>
				<option v-for="s in masters.activeStandards" :key="s.name" :value="s.name">{{ s.name }}</option>
			</select>
		</div>
		<DateStrip v-model="date" />

		<div v-if="data" class="grid grid-cols-2 gap-2 sm:grid-cols-4">
			<div class="panel p-3.5"><p class="figure text-2xl text-ink-800">{{ c.total ?? 0 }}</p><p class="text-2xs text-ink-500">classes</p></div>
			<div class="panel p-3.5"><p class="figure text-2xl text-emerald-600">{{ c["Completed"] ?? 0 }}</p><p class="text-2xs text-ink-500">completed</p></div>
			<div class="panel p-3.5"><p class="figure text-2xl text-amber-600">{{ (c["Partially Completed"] ?? 0) + (c["Not Taken"] ?? 0) }}</p><p class="text-2xs text-ink-500">partly / not taken</p></div>
			<div class="panel p-3.5"><p class="figure text-2xl text-rose-600">{{ overdue }}</p><p class="text-2xs text-ink-500">ended, not marked</p></div>
		</div>

		<TabBar
			v-model="filter"
			:tabs="[
				{ key: 'all', label: 'All', count: c.total ?? 0 },
				{ key: 'unmarked', label: 'Not marked', count: overdue },
				{ key: 'unassigned', label: 'No teacher', count: c.Unassigned ?? 0 },
			]"
		/>

		<div v-if="loading && !data" class="space-y-2"><SkeletonBlock v-for="i in 5" :key="i" class="h-16 rounded-panel" /></div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<div v-else-if="data && !slots.length" class="panel"><EmptyState title="Nothing here" body="No classes match for this day." /></div>
		<ul v-else class="panel divide-y divide-plum-50 overflow-hidden">
			<li v-for="s in slots" :key="s.id" class="flex items-start gap-3 p-3.5">
				<div class="w-[4.5rem] shrink-0">
					<p class="text-xs font-bold text-ink-800">{{ time12(s.from_time) }}</p>
					<p class="text-2xs text-ink-400">{{ time12(s.to_time) }}</p>
				</div>
				<span class="mt-1 h-8 w-1 shrink-0 rounded-full" :class="toneFor(s.subject).bar" />
				<div class="min-w-0 flex-1">
					<p class="flex flex-wrap items-center gap-2 text-sm font-bold text-ink-800">
						{{ s.subject }} <span class="font-semibold text-ink-500">· {{ s.batch_title }}</span> <GenderTag :gender="s.gender" />
					</p>
					<p class="text-xs" :class="s.staff ? 'text-ink-600' : 'font-semibold text-rose-600'">{{ s.staff_name || "No teacher assigned" }}<span v-if="s.activity" class="text-ink-400"> · {{ s.activity }}</span></p>
					<p v-if="s.log?.summary" class="mt-1 whitespace-pre-line text-2xs text-ink-600">{{ s.log.summary }}</p>
					<p v-if="s.log?.remarks" class="text-2xs italic text-ink-500">{{ s.log.remarks }}</p>
				</div>
				<StatusPill :status="state(s)" />
			</li>
		</ul>
	</div>
</template>
