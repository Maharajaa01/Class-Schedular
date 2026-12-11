<script setup lang="ts">
import { computed } from "vue"

import { toneFor } from "@/lib/subjects"

const props = defineProps<{ subject: string }>()
const tone = computed(() => toneFor(props.subject))
</script>

<template>
	<span class="chip" :class="tone.chip"><span class="h-1.5 w-1.5 rounded-full" :class="tone.dot" />{{ subject }}</span>
</template>
