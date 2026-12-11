<script setup lang="ts">
import EmptyState from "@/components/ui/EmptyState.vue"
</script>

<template>
	<EmptyState title="Page not found" body="That page doesn't exist. It may have been moved.">
		<RouterLink to="/" class="font-semibold text-plum-600 hover:underline">Go to Today</RouterLink>
	</EmptyState>
</template>
