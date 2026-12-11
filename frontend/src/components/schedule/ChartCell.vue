<script setup lang="ts">
import type { Slot } from "@/api/types"
import { time12 } from "@/lib/format"
import { toneFor } from "@/lib/subjects"

import PortionLines from "./PortionLines.vue"

/** One batch's classes on one day, styled like a cell of the printed chart. */
defineProps<{ slots: Slot[] }>()
</script>

<template>
	<div class="space-y-1.5">
		<div v-for="s in slots" :key="s.id || `${s.day}${s.from_time}`" class="overflow-hidden rounded-xl ring-1" :class="toneFor(s.subject).card">
			<div class="px-2.5 pt-2 text-center" :class="toneFor(s.subject).soft">
				<p class="text-sm font-extrabold leading-tight" :class="toneFor(s.subject).text">{{ s.subject }}</p>
				<p v-if="s.activity" class="pb-1.5 text-2xs font-bold text-ink-700">{{ s.activity }}</p>
				<p v-else class="pb-1.5" />
			</div>
			<div class="space-y-1 px-2.5 py-2">
				<PortionLines :slot="s" compact />
				<p class="pt-0.5 text-[11px] font-semibold text-ink-500">{{ time12(s.from_time) }}–{{ time12(s.to_time) }}</p>
				<p class="truncate text-[11px] text-ink-500">{{ s.staff_name || "No teacher" }}</p>
			</div>
		</div>
		<p v-if="!slots.length" class="py-3 text-center text-2xs text-ink-300">—</p>
	</div>
</template>
