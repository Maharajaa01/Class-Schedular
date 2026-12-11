<script setup lang="ts">
import { computed } from "vue"

const props = defineProps<{ status: string | null | undefined }>()

const CLASSES: Record<string, string> = {
	Completed: "bg-emerald-50 text-emerald-700 ring-emerald-200",
	"Partially Completed": "bg-amber-50 text-amber-800 ring-amber-200",
	"In Progress": "bg-amber-50 text-amber-800 ring-amber-200",
	"Not Taken": "bg-rose-50 text-rose-700 ring-rose-200",
	"Not Marked": "bg-slate-100 text-slate-600 ring-slate-200",
	"Not Started": "bg-slate-100 text-slate-600 ring-slate-200",
	Now: "bg-plum-600 text-white ring-plum-600",
	Next: "bg-gold-100 text-gold-700 ring-gold-300",
}
const cls = computed(() => CLASSES[props.status || ""] ?? "bg-slate-100 text-slate-600 ring-slate-200")
</script>

<template>
	<span v-if="status" class="inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-2xs font-semibold ring-1" :class="cls">
		{{ status }}
	</span>
</template>
