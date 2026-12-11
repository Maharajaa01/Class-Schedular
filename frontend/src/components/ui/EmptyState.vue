<script setup lang="ts">
import { Sparkles } from "lucide-vue-next"

defineProps<{ title: string; body?: string }>()
</script>

<template>
	<div class="flex flex-col items-center justify-center px-6 py-12 text-center">
		<div class="mb-3.5 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-plum-50 to-plum-100 text-plum-600 ring-1 ring-plum-200/60">
			<Sparkles class="h-6 w-6" />
		</div>
		<p class="text-base font-bold text-ink-800">{{ title }}</p>
		<p v-if="body" class="mx-auto mt-1.5 max-w-sm text-sm text-ink-500">{{ body }}</p>
		<div v-if="$slots.default" class="mt-5"><slot /></div>
	</div>
</template>
