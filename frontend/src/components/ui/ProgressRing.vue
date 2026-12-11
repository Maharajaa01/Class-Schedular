<script setup lang="ts">
import { computed } from "vue"

const props = withDefaults(defineProps<{ value: number; size?: number; stroke?: number }>(), { size: 56, stroke: 6 })
const r = computed(() => (props.size - props.stroke) / 2)
const c = computed(() => 2 * Math.PI * r.value)
</script>

<template>
	<div class="relative shrink-0" :style="{ width: `${size}px`, height: `${size}px` }" role="img" :aria-label="`${value}% done`">
		<svg :width="size" :height="size" class="-rotate-90">
			<circle :cx="size / 2" :cy="size / 2" :r="r" fill="none" :stroke-width="stroke" class="stroke-plum-100" />
			<circle
				:cx="size / 2"
				:cy="size / 2"
				:r="r"
				fill="none"
				:stroke-width="stroke"
				stroke-linecap="round"
				class="stroke-plum-600 transition-[stroke-dashoffset] duration-700"
				:stroke-dasharray="c"
				:stroke-dashoffset="c * (1 - Math.min(100, value) / 100)"
			/>
		</svg>
		<span class="figure absolute inset-0 flex items-center justify-center text-xs text-ink-800">{{ value }}%</span>
	</div>
</template>
