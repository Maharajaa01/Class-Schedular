<script setup lang="ts">
import { ChevronLeft, LogOut, WifiOff } from "lucide-vue-next"
import { computed } from "vue"
import { useRoute, useRouter } from "vue-router"

import { logout } from "@/api/client"
import { APP_ICON, applyUpdate, online, updateReady } from "@/lib/pwa"
import { useConfirm } from "@/stores/confirm"
import { useSession } from "@/stores/session"

import { activeKey, navFor, tabsFor } from "./navigation"

const session = useSession()
const route = useRoute()
const router = useRouter()
const confirm = useConfirm()

const groups = computed(() => navFor(session.isTeacher, session.isManager))
const tabs = computed(() => tabsFor(session.isTeacher, session.isManager))
const active = computed(() => activeKey(route))
const sub = computed(() => !!route.meta.sub)
const initials = computed(() =>
	session.displayName
		.split(/\s+/)
		.filter((w) => w.length > 1)
		.slice(0, 2)
		.map((w) => w[0])
		.join("")
		.toUpperCase(),
)

function goBack() {
	const state = window.history.state as { back?: string | null } | null
	if (state?.back) router.back()
	else router.push((route.meta.backTo as string) || "/")
}

async function signOut() {
	if (!(await confirm.ask({ title: "Sign out of BB Schedule?", confirmLabel: "Sign out" }))) return
	await logout()
	window.location.replace("/schedule/login")
}
</script>

<template>
	<div class="min-h-[100dvh] bg-paper">
		<div v-if="!online" class="sticky top-0 z-40 flex items-center justify-center gap-2 bg-ink-800 px-4 py-2 text-xs text-white" role="status">
			<WifiOff class="h-4 w-4 text-gold-400" /> You're offline. Changes can't be saved until you reconnect.
		</div>
		<div v-if="updateReady" class="sticky top-0 z-40 flex items-center justify-center gap-3 bg-plum-700 px-4 py-2 text-xs text-white" role="status">
			A new version of the app is ready.
			<button type="button" class="rounded-md bg-gold-400 px-2.5 py-1 font-bold text-plum-900 hover:bg-gold-300" @click="applyUpdate">Update</button>
		</div>

		<!-- desktop sidebar -->
		<aside class="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col bg-plum-800 text-plum-100 lg:flex">
			<div class="flex h-20 items-center gap-3 px-5">
				<img :src="APP_ICON" alt="" class="h-10 w-10 rounded-xl" />
				<div class="leading-tight">
					<p class="text-[15px] font-bold text-white">BB Schedule</p>
					<p class="text-2xs font-semibold text-gold-300">BB Academy</p>
				</div>
			</div>
			<nav class="flex-1 space-y-6 overflow-y-auto px-3.5 py-3" aria-label="Main">
				<div v-for="group in groups" :key="group.title">
					<p class="px-3 pb-2 text-2xs font-bold uppercase tracking-[0.14em] text-plum-300">{{ group.title }}</p>
					<div class="space-y-1">
						<RouterLink
							v-for="item in group.items"
							:key="item.key"
							:to="item.to"
							class="flex min-h-10 items-center gap-3 rounded-control px-3 text-sm font-medium transition-colors"
							:class="active === item.key ? 'bg-white text-plum-800 font-semibold' : 'text-plum-100 hover:bg-plum-700/70 hover:text-white'"
							:aria-current="active === item.key ? 'page' : undefined"
						>
							<component :is="item.icon" class="h-[18px] w-[18px]" :class="active === item.key ? 'text-plum-600' : 'text-plum-300'" />
							{{ item.label }}
						</RouterLink>
					</div>
				</div>
			</nav>
			<div class="flex items-center gap-3 border-t border-plum-700 px-4 py-3.5">
				<div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gold-400 text-xs font-bold text-plum-900">{{ initials }}</div>
				<div class="min-w-0 flex-1 leading-tight">
					<p class="truncate text-sm font-bold text-white">{{ session.displayName }}</p>
					<p class="truncate text-2xs text-plum-300">{{ session.roleLabel }}</p>
				</div>
				<button type="button" class="rounded-control p-2 text-plum-300 hover:bg-plum-700 hover:text-white" aria-label="Sign out" @click="signOut">
					<LogOut class="h-[18px] w-[18px]" />
				</button>
			</div>
		</aside>

		<!-- mobile top bar -->
		<header class="sticky top-0 z-20 flex h-14 items-center gap-2 bg-plum-700 px-3 text-white lg:hidden">
			<button v-if="sub" type="button" class="rounded-control p-2 hover:bg-plum-600" aria-label="Back" @click="goBack">
				<ChevronLeft class="h-5 w-5" />
			</button>
			<img v-else :src="APP_ICON" alt="" class="ml-1 h-8 w-8 rounded-lg" />
			<p class="flex-1 truncate text-base font-bold">{{ route.meta.title }}</p>
			<RouterLink to="/more" class="flex h-8 w-8 items-center justify-center rounded-full bg-gold-400 text-2xs font-bold text-plum-900" aria-label="Account">{{ initials }}</RouterLink>
		</header>

		<main class="pb-[calc(5.5rem+env(safe-area-inset-bottom))] lg:pb-12 lg:pl-64">
			<div class="mx-auto max-w-6xl px-4 pt-5 sm:px-6 lg:px-10 lg:pt-9">
				<RouterView v-slot="{ Component }">
					<component :is="Component" :key="route.path" />
				</RouterView>
			</div>
		</main>

		<!-- mobile tabs -->
		<nav v-if="!sub" class="fixed inset-x-0 bottom-0 z-30 border-t border-plum-100 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden" aria-label="Main">
			<div class="grid" :style="{ gridTemplateColumns: `repeat(${tabs.length}, minmax(0, 1fr))` }">
				<RouterLink
					v-for="t in tabs"
					:key="t.key"
					:to="t.to"
					class="relative flex min-h-16 flex-col items-center justify-center gap-1 text-2xs font-semibold transition-colors"
					:class="active === t.key ? 'text-plum-700' : 'text-ink-400 hover:text-ink-600'"
					:aria-current="active === t.key ? 'page' : undefined"
				>
					<span v-if="active === t.key" class="absolute top-0 h-1 w-8 rounded-b-full bg-gold-400" />
					<component :is="t.icon" class="h-[22px] w-[22px]" :stroke-width="active === t.key ? 2.4 : 1.8" />
					<span>{{ t.label }}</span>
				</RouterLink>
			</div>
		</nav>
	</div>
</template>
