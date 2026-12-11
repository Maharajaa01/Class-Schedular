<script setup lang="ts">
import { Pencil, Plus, Printer } from "lucide-vue-next"
import { computed, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"

import { getBoard } from "@/api/sched"
import ChartCell from "@/components/schedule/ChartCell.vue"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import GenderTag from "@/components/ui/GenderTag.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import TabBar from "@/components/ui/TabBar.vue"
import { WEEKDAYS, weekdayOf, todayIso } from "@/lib/format"
import { useLoad } from "@/lib/useLoad"
import { useMasters } from "@/stores/masters"
import { useSession } from "@/stores/session"

const masters = useMasters()
const session = useSession()
const route = useRoute()
const router = useRouter()
const standard = ref(typeof route.query.standard === "string" ? route.query.standard : masters.activeStandards[0]?.name || "")
const { data, loading, error, load } = useLoad(() => (standard.value ? getBoard(standard.value) : Promise.resolve(null)))
watch(standard, (s) => {
	router.replace({ query: { standard: s } })
	void load()
})
const day = ref<string>(weekdayOf(todayIso()))
const slotsFor = (b: NonNullable<typeof data.value>["batches"][number], d: string) => (b.plan?.slots ?? []).filter((s) => s.day === d)
const printPage = () => window.print()
const anyPlans = computed(() => data.value?.batches.some((b) => b.plan))
</script>

<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-end justify-between gap-3 print:hidden">
			<div>
				<p class="eyebrow">{{ session.isManager ? "Weekly planner" : "Weekly chart" }}</p>
				<h1 class="text-2xl font-extrabold">Weekly class schedule &amp; study plan</h1>
				<p class="mt-1 text-sm text-ink-500">{{ session.isManager ? "Pick a standard, then edit a batch's week." : "The plan every batch follows this week." }}</p>
			</div>
			<AppButton v-if="anyPlans" variant="secondary" size="sm" class="hidden lg:inline-flex" @click="printPage"><Printer class="h-4 w-4" /> Print</AppButton>
		</div>

		<div v-if="!masters.activeStandards.length" class="panel">
			<EmptyState title="No standards yet" :body="session.isManager ? 'Start by adding a standard (e.g. 10th Std) and its batches.' : 'The weekly plan has not been set up yet.'">
				<RouterLink v-if="session.isManager" to="/setup" class="font-semibold text-plum-600 hover:underline">Open setup</RouterLink>
			</EmptyState>
		</div>
		<template v-else>
			<TabBar v-model="standard" :tabs="masters.activeStandards.map((s) => ({ key: s.name, label: s.name }))" class="print:hidden" />

			<div v-if="loading && !data" class="space-y-3">
				<SkeletonBlock v-for="i in 3" :key="i" class="h-36 rounded-panel" />
			</div>
			<ErrorState v-else-if="error" :message="error" @retry="load" />
			<div v-else-if="data && !data.batches.length" class="panel">
				<EmptyState :title="`No batches in ${standard}`" body="Add batches (with Girls / Boys) for this standard first.">
					<RouterLink v-if="session.isManager" to="/setup" class="font-semibold text-plum-600 hover:underline">Add batches</RouterLink>
				</EmptyState>
			</div>
			<template v-else-if="data">
				<!-- printed-chart header (print and desktop) -->
				<div class="hidden rounded-panel bg-plum-700 px-6 py-4 text-center text-white print:block lg:block">
					<p class="text-xs font-bold uppercase tracking-[0.2em] text-gold-300">BB Academy</p>
					<p class="text-xl font-extrabold">{{ standard }} – Weekly Class Schedule &amp; Study Plan</p>
				</div>

				<!-- desktop: batches x days -->
				<div class="hidden overflow-x-auto rounded-panel bg-white ring-1 ring-plum-100 lg:block print:block">
					<table class="w-full min-w-[980px] table-fixed border-separate border-spacing-1.5">
						<thead>
							<tr>
								<th class="w-32 rounded-xl bg-plum-600 py-2 text-xs font-bold text-white">Batch</th>
								<th v-for="d in WEEKDAYS" :key="d" class="rounded-xl py-2 text-xs font-bold" :class="d === weekdayOf(todayIso()) ? 'bg-gold-400 text-plum-900' : 'bg-plum-600 text-white'">{{ d }}</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="b in data.batches" :key="b.name" class="align-top">
								<th class="rounded-xl p-3 text-left align-middle" :class="b.gender === 'Girls' ? 'bg-pink-50' : b.gender === 'Boys' ? 'bg-sky-50' : 'bg-plum-50'">
									<p class="text-sm font-extrabold text-ink-800">{{ b.batch_name }}</p>
									<GenderTag :gender="b.gender" />
									<div class="mt-2 print:hidden">
										<RouterLink v-if="session.isManager" :to="`/chart/${encodeURIComponent(b.name)}`" class="inline-flex items-center gap-1 text-2xs font-bold text-plum-600 hover:underline">
											<component :is="b.plan ? Pencil : Plus" class="h-3 w-3" /> {{ b.plan ? "Edit week" : "Create plan" }}
										</RouterLink>
										<p v-else-if="!b.plan" class="text-2xs text-ink-400">No plan yet</p>
									</div>
								</th>
								<td v-for="d in WEEKDAYS" :key="d" class="align-top">
									<ChartCell :slots="slotsFor(b, d)" />
								</td>
							</tr>
						</tbody>
					</table>
				</div>

				<!-- phone: one day at a time -->
				<div class="space-y-3 lg:hidden print:hidden">
					<div class="-mx-4 flex gap-1.5 overflow-x-auto px-4 pb-1 [scrollbar-width:none]">
						<button
							v-for="d in WEEKDAYS"
							:key="d"
							type="button"
							class="min-h-9 shrink-0 rounded-full px-3.5 text-xs font-bold ring-1"
							:class="day === d ? 'bg-plum-600 text-white ring-plum-600' : 'bg-white text-ink-600 ring-plum-100'"
							@click="day = d"
						>
							{{ d.slice(0, 3) }}
						</button>
					</div>
					<section v-for="b in data.batches" :key="b.name" class="panel p-3">
						<div class="mb-2 flex items-center justify-between gap-2">
							<p class="flex items-center gap-2 text-sm font-extrabold text-ink-800">{{ b.batch_name }} <GenderTag :gender="b.gender" /></p>
							<RouterLink v-if="session.isManager" :to="`/chart/${encodeURIComponent(b.name)}`" class="inline-flex items-center gap-1 text-xs font-bold text-plum-600">
								<component :is="b.plan ? Pencil : Plus" class="h-3.5 w-3.5" /> {{ b.plan ? "Edit" : "Create plan" }}
							</RouterLink>
						</div>
						<ChartCell :slots="slotsFor(b, day)" />
					</section>
				</div>

				<div class="flex flex-wrap justify-center gap-x-5 gap-y-1 rounded-panel bg-white px-4 py-3 text-2xs text-ink-500 ring-1 ring-plum-100">
					<span><b class="text-ink-700">HW</b> – Homework portion</span>
					<span><b class="text-ink-700">Com</b> – Completed portion</span>
					<span><b class="text-ink-700">Ex</b> – Excellent portion</span>
					<span><b class="text-ink-700">Test</b> – Test / revision test</span>
				</div>
			</template>
		</template>
	</div>
</template>
