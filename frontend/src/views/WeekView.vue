<script setup lang="ts">
import { ChevronLeft, ChevronRight } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { getWeek } from "@/api/sched"
import GenderTag from "@/components/ui/GenderTag.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import { addDays, dayNum, mondayOf, shortDate, time12, todayIso } from "@/lib/format"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"

const start = ref(mondayOf(todayIso()))
const { data, loading, error, load } = useLoad(() => getWeek(start.value))
watch(start, () => void load())
const today = todayIso()
const total = computed(() => data.value?.days.reduce((n, d) => n + d.slots.length, 0) ?? 0)
const hours = computed(() => {
	let mins = 0
	for (const d of data.value?.days ?? [])
		for (const s of d.slots) {
			const [fh, fm] = s.from_time.split(":").map(Number)
			const [th, tm] = s.to_time.split(":").map(Number)
			mins += th! * 60 + tm! - (fh! * 60 + fm!)
		}
	return Math.round((mins / 60) * 10) / 10
})
const STATUS_DOT: Record<string, string> = { Completed: "bg-emerald-500", "Partially Completed": "bg-amber-500", "Not Taken": "bg-rose-500" }
</script>

<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<p class="eyebrow">My timetable</p>
				<h1 class="text-2xl font-extrabold">Week of {{ shortDate(start) }}</h1>
				<p v-if="data" class="mt-1 text-sm text-ink-500">{{ total }} classes · {{ hours }} hours</p>
			</div>
			<div class="flex items-center gap-1 rounded-control bg-white p-1 ring-1 ring-plum-100">
				<button type="button" class="rounded-[10px] p-2 hover:bg-plum-50" aria-label="Previous week" @click="start = addDays(start, -7)"><ChevronLeft class="h-4 w-4" /></button>
				<button type="button" class="rounded-[10px] px-3 py-1.5 text-xs font-bold text-plum-700 hover:bg-plum-50" @click="start = mondayOf(today)">This week</button>
				<button type="button" class="rounded-[10px] p-2 hover:bg-plum-50" aria-label="Next week" @click="start = addDays(start, 7)"><ChevronRight class="h-4 w-4" /></button>
			</div>
		</div>

		<div v-if="loading && !data" class="grid gap-3 lg:grid-cols-7">
			<SkeletonBlock v-for="i in 7" :key="i" class="h-40 rounded-panel" />
		</div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<div v-else-if="data" class="grid gap-3 lg:grid-cols-7">
			<section v-for="d in data.days" :key="d.date" class="rounded-panel bg-white p-2.5 ring-1" :class="d.date === today ? 'ring-2 ring-gold-400' : 'ring-plum-100'">
				<RouterLink :to="{ path: '/', query: d.date === today ? {} : { date: d.date } }" class="mb-2 flex items-center gap-2 rounded-control px-1.5 py-1 hover:bg-plum-50">
					<span class="figure text-xl" :class="d.date === today ? 'text-plum-600' : 'text-ink-800'">{{ dayNum(d.date) }}</span>
					<span class="text-xs font-bold uppercase tracking-wide text-ink-500">{{ d.weekday.slice(0, 3) }}</span>
					<span v-if="d.date === today" class="chip ml-auto bg-gold-100 text-gold-700">Today</span>
					<span v-else class="ml-auto text-2xs text-ink-400">{{ d.slots.length || "" }}</span>
				</RouterLink>
				<p v-if="!d.slots.length" class="px-1.5 pb-2 text-2xs text-ink-400">Free</p>
				<div class="space-y-1.5">
					<RouterLink
						v-for="s in d.slots"
						:key="s.id"
						:to="{ path: '/', query: d.date === today ? {} : { date: d.date } }"
						class="block rounded-control p-2 ring-1 transition-transform hover:-translate-y-0.5"
						:class="toneFor(s.subject).card"
					>
						<div class="flex items-center justify-between gap-1">
							<p class="text-2xs font-bold text-ink-600">{{ time12(s.from_time) }}</p>
							<span v-if="s.log_status" class="h-2 w-2 rounded-full" :class="STATUS_DOT[s.log_status]" :title="s.log_status" />
						</div>
						<p class="text-sm font-extrabold" :class="toneFor(s.subject).text">{{ s.subject }}</p>
						<p class="truncate text-2xs font-semibold text-ink-600">{{ s.batch_title }}</p>
						<div class="mt-1 flex flex-wrap gap-1">
							<GenderTag :gender="s.gender" />
							<span v-if="s.activity" class="chip bg-white/80 text-ink-600">{{ s.activity }}</span>
						</div>
					</RouterLink>
				</div>
			</section>
		</div>
	</div>
</template>
