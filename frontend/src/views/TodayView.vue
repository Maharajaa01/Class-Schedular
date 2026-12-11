<script setup lang="ts">
import { CalendarCheck2, Coffee } from "lucide-vue-next"
import { computed, onBeforeUnmount, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"

import { getDay } from "@/api/sched"
import type { DaySlot } from "@/api/types"
import DateStrip from "@/components/schedule/DateStrip.vue"
import MarkClassSheet from "@/components/schedule/MarkClassSheet.vue"
import SlotCard from "@/components/schedule/SlotCard.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import { greeting, longDate, nowMinutes, time12, todayIso, toMinutes } from "@/lib/format"
import { useLoad } from "@/lib/useLoad"
import { useSession } from "@/stores/session"

const session = useSession()
const route = useRoute()
const router = useRouter()
const date = ref(typeof route.query.date === "string" ? route.query.date : todayIso())
const { data, loading, error, load } = useLoad(() => getDay(date.value))
watch(date, (d) => {
	router.replace({ query: d === todayIso() ? {} : { date: d } })
	void load()
})

// re-evaluate "now / next" every minute
const clock = ref(nowMinutes())
const timer = window.setInterval(() => (clock.value = nowMinutes()), 60_000)
onBeforeUnmount(() => window.clearInterval(timer))

const slots = computed(() => data.value?.slots ?? [])
const nextId = computed(() => (data.value?.is_today ? slots.value.find((s) => toMinutes(s.from_time) > clock.value)?.id : undefined))
function phase(s: DaySlot): "now" | "next" | "past" | "later" {
	if (!data.value) return "later"
	const today = todayIso()
	if (data.value.date < today) return "past"
	if (data.value.date > today) return "later"
	if (toMinutes(s.from_time) <= clock.value && clock.value < toMinutes(s.to_time)) return "now"
	if (toMinutes(s.to_time) <= clock.value) return "past"
	return s.id === nextId.value ? "next" : "later"
}
const canMark = computed(() => !!data.value && data.value.date <= todayIso())
const marked = computed(() => slots.value.filter((s) => s.log).length)
const pendingPortions = computed(() => {
	const seen = new Set<string>()
	let n = 0
	for (const s of slots.value) {
		const key = `${s.batch}|${s.subject}`
		if (seen.has(key) || !s.subject_progress) continue
		seen.add(key)
		n += s.subject_progress.portions_pending
	}
	return n
})
const current = computed(() => slots.value.find((s) => phase(s) === "now") || slots.value.find((s) => phase(s) === "next"))

const marking = ref<DaySlot | null>(null)
function onSaved() {
	marking.value = null
	void load()
}
</script>

<template>
	<div class="space-y-5">
		<!-- hero -->
		<section class="relative overflow-hidden rounded-panel bg-plum-700 p-5 text-white sm:p-6">
			<div class="pointer-events-none absolute -right-10 -top-16 h-48 w-48 rounded-full bg-plum-500/40" />
			<div class="pointer-events-none absolute -bottom-20 right-24 h-40 w-40 rounded-full bg-gold-400/20" />
			<p class="relative text-sm font-medium text-plum-200">{{ greeting() }}, {{ session.firstName }}</p>
			<h1 class="relative mt-1 text-2xl font-extrabold text-white sm:text-3xl">{{ longDate(date) }}</h1>
			<div class="relative mt-4 grid grid-cols-3 gap-2 sm:max-w-md">
				<div class="rounded-control bg-white/10 p-3">
					<p class="figure text-2xl">{{ data ? slots.length : "–" }}</p>
					<p class="text-2xs text-plum-200">classes</p>
				</div>
				<div class="rounded-control bg-white/10 p-3">
					<p class="figure text-2xl">{{ data ? marked : "–" }}</p>
					<p class="text-2xs text-plum-200">marked</p>
				</div>
				<div class="rounded-control bg-white/10 p-3">
					<p class="figure text-2xl text-gold-300">{{ data ? pendingPortions : "–" }}</p>
					<p class="text-2xs text-plum-200">portions pending</p>
				</div>
			</div>
			<p v-if="current" class="relative mt-4 inline-flex items-center gap-2 rounded-full bg-gold-400 px-3 py-1 text-xs font-bold text-plum-900">
				{{ phase(current) === "now" ? "Now" : "Next" }}: {{ current.subject }} · {{ current.batch_title }} · {{ time12(current.from_time) }}
			</p>
		</section>

		<DateStrip v-model="date" />

		<div v-if="loading && !data" class="space-y-3">
			<SkeletonBlock v-for="i in 3" :key="i" class="h-44 rounded-panel" />
		</div>
		<ErrorState v-else-if="error" :message="error" @retry="load" />
		<div v-else-if="data && !slots.length" class="panel">
			<EmptyState :title="`No classes on ${data.weekday}`" body="Nothing is planned for you this day. If that looks wrong, ask the Schedule Manager to check the weekly plan.">
				<Coffee class="mx-auto h-6 w-6 text-gold-500" />
			</EmptyState>
		</div>
		<ol v-else class="space-y-4">
			<li v-for="s in slots" :key="s.id" class="lg:grid lg:grid-cols-[6.5rem,1fr] lg:gap-4">
				<div class="hidden pt-3 text-right lg:block">
					<p class="figure text-base text-ink-800">{{ time12(s.from_time) }}</p>
					<p class="text-2xs font-semibold text-ink-400">to {{ time12(s.to_time) }}</p>
				</div>
				<div class="relative">
					<div class="mb-1.5 flex items-center gap-2 text-xs font-bold text-ink-500 lg:hidden">
						<span class="figure text-base text-ink-800">{{ time12(s.from_time) }}</span>
						<span class="h-px flex-1 bg-plum-100" />
					</div>
					<SlotCard :slot="s" :phase="phase(s)" :can-mark="canMark" @mark="marking = s" />
				</div>
			</li>
		</ol>

		<p v-if="data && slots.length" class="flex items-center justify-center gap-2 pb-2 text-2xs text-ink-400">
			<CalendarCheck2 class="h-3.5 w-3.5" /> Mark each class after it ends so syllabus progress stays up to date.
		</p>

		<MarkClassSheet :open="!!marking" :slot="marking" :date="date" @close="marking = null" @saved="onSaved" />
	</div>
</template>
