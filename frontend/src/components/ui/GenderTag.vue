<script setup lang="ts">
import { GENDER_STYLE } from "@/lib/subjects"

defineProps<{ gender: string | null | undefined }>()
</script>

<template>
	<span v-if="gender" class="chip" :class="GENDER_STYLE[gender] || 'bg-slate-100 text-slate-700'">{{ gender }}</span>
</template>
