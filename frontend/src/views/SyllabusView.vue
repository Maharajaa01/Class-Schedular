<script setup lang="ts">
import { computed, ref, watch } from "vue"

import { getLessons } from "@/api/sched"
import type { Lesson } from "@/api/types"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import { toneFor } from "@/lib/subjects"
import { useLoad } from "@/lib/useLoad"
import { useMasters } from "@/stores/masters"

/** Lessons and portions as BB Academy has them. Read-only: edit them on the tuition site. */
const masters = useMasters()
const standard = ref(masters.activeStandards[0]?.name ?? "")
const subjects = computed(() => masters.subjectsFor(standard.value))
const subject = ref(subjects.value[0]?.name ?? "")
// keep the subject valid for the chosen standard
watch(subjects, (list) => {
	if (!list.some((s) => s.name === subject.value)) subject.value = list[0]?.name ?? ""
})
const { data, loading, error, load } = useLoad(() => (standard.value && subject.value ? getLessons(standard.value, subject.value) : Promise.resolve([] as Lesson[])))
watch([standard, subject], () => void load())
const totalPortions = computed(() => (data.value ?? []).reduce((n, l) => n + l.portions.length, 0))
</script>

<template>
	<div class="space-y-5">
		<div>
			<p class="eyebrow">Syllabus</p>
			<h1 class="text-2xl font-extrabold">Lessons &amp; portions</h1>
			<p class="mt-1 text-sm text-ink-500">From BB Academy: add or change lessons there. Teachers tick these portions off as they finish them; whatever is left shows as pending.</p>
		</div>

		<div class="flex flex-wrap gap-2">
			<select v-model="standard" class="field w-auto" aria-label="Standard">
				<option v-for="s in masters.activeStandards" :key="s.name" :value="s.name">{{ s.name }}</option>
			</select>
			<div class="flex flex-wrap gap-1.5">
				<button
					v-for="s in subjects"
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
			<EmptyState title="No standards or subjects" body="They come from BB Academy." />
		</div>
		<template v-else>
			<p class="text-sm text-ink-600"><b>{{ data?.length ?? 0 }}</b> lessons · <b>{{ totalPortions }}</b> portions</p>
			<div v-if="loading && !data" class="space-y-2"><SkeletonBlock v-for="i in 4" :key="i" class="h-16 rounded-panel" /></div>
			<ErrorState v-else-if="error" :message="error" @retry="load" />
			<div v-else-if="!data?.length" class="panel">
				<EmptyState :title="`No ${subject} lessons for ${standard}`" body="Add them in BB Academy (Lesson)." />
			</div>
			<ul v-else class="space-y-2">
				<li v-for="l in data" :key="l.id" class="panel flex items-start gap-3 p-4">
					<span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold" :class="toneFor(subject).chip">{{ l.lesson_no }}</span>
					<div class="min-w-0 flex-1">
						<p class="text-sm font-bold text-ink-800">{{ l.title }}</p>
						<div v-if="l.portions.length" class="mt-1.5 flex flex-wrap gap-1">
							<span v-for="p in l.portions" :key="p.id" class="chip bg-plum-50 text-ink-600">{{ p.title }}</span>
						</div>
						<p v-else class="mt-0.5 text-2xs text-ink-400">No portions: tracked as a whole lesson</p>
					</div>
				</li>
			</ul>
		</template>
	</div>
</template>
