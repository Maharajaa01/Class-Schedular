<script setup lang="ts">
import { ChevronLeft, ChevronRight } from "lucide-vue-next"
import { computed } from "vue"

import { addDays, dayNum, mondayOf, todayIso, weekdayOf } from "@/lib/format"

/** A Mon-Sun strip for picking a day, with arrows to move a week at a time. */
const props = defineProps<{ modelValue: string }>()
const emit = defineEmits<{ "update:modelValue": [value: string] }>()

const today = todayIso()
const days = computed(() => {
	const monday = mondayOf(props.modelValue)
	return Array.from({ length: 7 }, (_, i) => addDays(monday, i))
})
const label = computed(() => {
	const first = new Date(days.value[0]!)
	return first.toLocaleDateString("en-IN", { month: "long", year: "numeric" })
})
</script>

<template>
	<div class="panel p-2.5">
		<div class="mb-1.5 flex items-center justify-between px-1">
			<button type="button" class="rounded-control p-1.5 text-ink-500 hover:bg-plum-50" aria-label="Previous week" @click="emit('update:modelValue', addDays(modelValue, -7))">
				<ChevronLeft class="h-4 w-4" />
			</button>
			<button type="button" class="text-xs font-bold text-ink-600" @click="emit('update:modelValue', today)">
				{{ label }}<span v-if="modelValue !== today" class="ml-2 font-semibold text-plum-600">· Back to today</span>
			</button>
			<button type="button" class="rounded-control p-1.5 text-ink-500 hover:bg-plum-50" aria-label="Next week" @click="emit('update:modelValue', addDays(modelValue, 7))">
				<ChevronRight class="h-4 w-4" />
			</button>
		</div>
		<div class="grid grid-cols-7 gap-1">
			<button
				v-for="d in days"
				:key="d"
				type="button"
				class="flex flex-col items-center rounded-control py-2 transition-colors"
				:class="d === modelValue ? 'bg-plum-600 text-white' : d === today ? 'bg-gold-100 text-plum-800' : 'text-ink-600 hover:bg-plum-50'"
				:aria-pressed="d === modelValue"
				:aria-label="weekdayOf(d)"
				@click="emit('update:modelValue', d)"
			>
				<span class="text-[11px] font-semibold uppercase tracking-wide" :class="d === modelValue ? 'text-plum-200' : 'text-ink-400'">{{ weekdayOf(d).slice(0, 3) }}</span>
				<span class="figure text-lg">{{ dayNum(d) }}</span>
			</button>
		</div>
	</div>
</template>
