<script setup lang="ts">
import { computed } from "vue"

import { PORTION_FIELDS, type Slot } from "@/api/types"

/** The Test Portion / HW / Com / Ex / Test lines of a slot, as printed on the chart. */
const props = defineProps<{ slot: Pick<Slot, "test_portion" | "homework" | "completed_portion" | "excellent_portion" | "test" | "remarks">; compact?: boolean }>()
const lines = computed(() => PORTION_FIELDS.filter((f) => (props.slot[f.key] || "").trim()).map((f) => ({ ...f, value: props.slot[f.key] })))
</script>

<template>
	<!-- compact (chart cells): "HW: Ln 1 to 11" lines so narrow columns stay readable -->
	<div v-if="compact && (lines.length || slot.remarks)" class="space-y-0.5 text-2xs leading-snug text-ink-800">
		<p v-for="l in lines" :key="l.key" class="whitespace-pre-line" :title="l.long"><b class="text-ink-500">{{ l.short }}:</b> {{ l.value }}</p>
		<p v-if="slot.remarks" class="whitespace-pre-line italic text-rose-700">{{ slot.remarks }}</p>
	</div>
	<dl v-else-if="lines.length || slot.remarks" class="grid grid-cols-[auto,1fr] gap-x-3 gap-y-1 text-sm">
		<template v-for="l in lines" :key="l.key">
			<dt class="font-bold text-ink-500" :title="l.long">{{ l.short }}</dt>
			<dd class="whitespace-pre-line text-ink-800">{{ l.value }}</dd>
		</template>
		<template v-if="slot.remarks">
			<dt class="font-bold text-ink-500">Note</dt>
			<dd class="whitespace-pre-line italic text-ink-600">{{ slot.remarks }}</dd>
		</template>
	</dl>
</template>
