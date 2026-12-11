<script setup lang="ts">
import { ChevronRight, Download, LogOut, Share } from "lucide-vue-next"
import { computed, ref } from "vue"

import { logout } from "@/api/client"
import { navFor } from "@/layouts/navigation"
import { canInstall, isIOS, isStandalone, promptInstall } from "@/lib/pwa"
import { useConfirm } from "@/stores/confirm"
import { useSession } from "@/stores/session"

const session = useSession()
const confirm = useConfirm()
const groups = computed(() => navFor(session.isTeacher, session.isManager))
const iosHint = ref(false)
const showInstall = computed(() => !isStandalone() && (canInstall.value || isIOS()))

async function install() {
	if (isIOS()) iosHint.value = !iosHint.value
	else await promptInstall()
}
async function signOut() {
	if (!(await confirm.ask({ title: "Sign out of BB Schedule?", confirmLabel: "Sign out" }))) return
	await logout()
	window.location.replace("/schedule/login")
}
</script>

<template>
	<div class="space-y-6">
		<div class="panel flex items-center gap-4 p-5">
			<div class="flex h-12 w-12 items-center justify-center rounded-full bg-gold-400 text-base font-bold text-plum-900">
				{{ session.firstName.slice(0, 1) }}
			</div>
			<div class="min-w-0">
				<p class="truncate text-base font-bold text-ink-800">{{ session.displayName }}</p>
				<p class="truncate text-xs text-ink-500">{{ session.roleLabel }} · {{ session.boot?.user }}</p>
			</div>
		</div>

		<div v-for="group in groups" :key="group.title">
			<p class="eyebrow mb-2 px-1">{{ group.title }}</p>
			<div class="panel divide-y divide-plum-50 overflow-hidden">
				<RouterLink v-for="item in group.items" :key="item.key" :to="item.to" class="flex min-h-14 items-center gap-3 px-4 hover:bg-plum-50">
					<component :is="item.icon" class="h-5 w-5 text-plum-500" />
					<span class="flex-1 text-sm font-semibold text-ink-700">{{ item.label }}</span>
					<ChevronRight class="h-4 w-4 text-ink-400" />
				</RouterLink>
			</div>
		</div>

		<div class="panel divide-y divide-plum-50 overflow-hidden">
			<button v-if="showInstall" type="button" class="flex min-h-14 w-full items-center gap-3 px-4 text-left hover:bg-plum-50" @click="install">
				<Download class="h-5 w-5 text-plum-500" />
				<span class="flex-1 text-sm font-semibold text-ink-700">Install app on this phone</span>
			</button>
			<p v-if="iosHint" class="flex items-center gap-2 bg-gold-50 px-4 py-3 text-xs text-ink-600">
				<Share class="h-4 w-4" /> Tap Share in Safari, then "Add to Home Screen".
			</p>
			<button type="button" class="flex min-h-14 w-full items-center gap-3 px-4 text-left text-rose-600 hover:bg-rose-50" @click="signOut">
				<LogOut class="h-5 w-5" />
				<span class="flex-1 text-sm font-semibold">Sign out</span>
			</button>
		</div>
	</div>
</template>
