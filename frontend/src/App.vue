<script setup lang="ts">
import { computed } from "vue"
import { useRoute } from "vue-router"

import ConfirmHost from "@/components/ui/ConfirmHost.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import SkeletonBlock from "@/components/ui/SkeletonBlock.vue"
import ToastHost from "@/components/ui/ToastHost.vue"
import AppShell from "@/layouts/AppShell.vue"
import { logout } from "@/api/client"
import { useSession } from "@/stores/session"

const route = useRoute()
const session = useSession()
const isPublic = computed(() => !!route.meta.public)

async function signOut() {
	await logout()
	window.location.replace("/schedule/login")
}
</script>

<template>
	<RouterView v-if="isPublic" />
	<template v-else>
		<div v-if="session.error" class="mx-auto max-w-md px-4 pt-24">
			<ErrorState :message="session.error" @retry="session.load()" />
		</div>
		<div v-else-if="session.boot && !session.boot.has_access" class="mx-auto max-w-md px-6 pt-24">
			<div class="panel p-7 text-center">
				<h1 class="text-xl font-bold">Account not linked</h1>
				<p class="mt-2 text-sm leading-relaxed text-ink-500">
					BB Schedule is for academy staff. Ask the office to link your login ({{ session.boot.user }}) to your Employee record, then sign in again.
				</p>
				<button type="button" class="mt-5 text-sm font-semibold text-plum-600 hover:underline" @click="signOut">Sign out</button>
			</div>
		</div>
		<AppShell v-else-if="session.boot" />
		<div v-else class="mx-auto max-w-5xl space-y-4 px-4 pt-20 lg:pl-72" aria-busy="true">
			<SkeletonBlock class="h-8 w-48 rounded-xl" />
			<SkeletonBlock class="h-40 rounded-2xl" />
			<SkeletonBlock class="h-24 rounded-2xl" />
		</div>
	</template>
	<ToastHost />
	<ConfirmHost />
</template>
