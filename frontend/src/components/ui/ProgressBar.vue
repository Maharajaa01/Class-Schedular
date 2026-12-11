<script setup lang="ts">
/** Thin progress bar with the value in words for screen readers. */
defineProps<{ value: number; tone?: string; label?: string }>()
</script>

<template>
	<div class="h-2 w-full overflow-hidden rounded-full bg-plum-100/70" role="progressbar" :aria-valuenow="value" aria-valuemin="0" aria-valuemax="100" :aria-label="label">
		<div class="h-full rounded-full transition-[width] duration-500" :class="tone || 'bg-plum-500'" :style="{ width: `${Math.min(100, Math.max(0, value))}%` }" />
	</div>
</template>
