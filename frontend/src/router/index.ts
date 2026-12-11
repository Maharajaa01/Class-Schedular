import { createRouter, createWebHistory } from "vue-router"

import { useMasters } from "@/stores/masters"
import { useSession } from "@/stores/session"

declare module "vue-router" {
	interface RouteMeta {
		title?: string
		/** sign-in page: no app shell, no boot data */
		public?: boolean
		/** detail pages: phones show a back button and hide the tab bar */
		sub?: boolean
		backTo?: string
		/** nav item this page belongs to */
		nav?: string
		/** Schedule Manager only (the server enforces it; this only avoids a dead end) */
		manager?: boolean
		/** needs a linked Employee (own classes) */
		teacher?: boolean
	}
}

const v = (name: string) => () => import(`../views/${name}.vue`)

export const router = createRouter({
	history: createWebHistory("/schedule/"),
	scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
	routes: [
		{ path: "/login", name: "login", component: v("LoginView"), meta: { title: "Sign in", public: true } },
		{ path: "/", name: "today", component: v("TodayView"), meta: { title: "Today", teacher: true } },
		{ path: "/week", name: "week", component: v("WeekView"), meta: { title: "My week", teacher: true } },
		{ path: "/progress", name: "progress", component: v("ProgressView"), meta: { title: "Syllabus progress" } },
		{
			path: "/progress/:batch/:subject",
			name: "progress-detail",
			component: v("ProgressDetailView"),
			props: true,
			meta: { title: "Lessons", sub: true, backTo: "/progress", nav: "progress" },
		},
		{ path: "/chart", name: "chart", component: v("ChartView"), meta: { title: "Weekly chart" } },
		{
			path: "/chart/:batch",
			name: "plan",
			component: v("PlanEditView"),
			props: true,
			meta: { title: "Weekly plan", sub: true, backTo: "/chart", nav: "chart" },
		},
		{ path: "/overview", name: "overview", component: v("OverviewView"), meta: { title: "Daily overview", manager: true } },
		{ path: "/syllabus", name: "syllabus", component: v("SyllabusView"), meta: { title: "Syllabus", manager: true } },
		{ path: "/setup", name: "setup", component: v("SetupView"), meta: { title: "Setup", manager: true } },
		{ path: "/more", name: "more", component: v("MoreView"), meta: { title: "More" } },
		{ path: "/:pathMatch(.*)*", name: "not-found", component: v("NotFoundView"), meta: { title: "Not found" } },
	],
})

const isGuest = () => window.bbsched_guest === 1

router.beforeEach(async (to) => {
	if (isGuest() && !to.meta.public) {
		return { name: "login", query: to.fullPath !== "/" ? { redirect: to.fullPath } : {} }
	}
	if (to.meta.public) return true
	const session = useSession()
	if (!session.boot && !session.error) await session.load()
	if (!session.boot || !session.boot.has_access) return true // App.vue explains
	await useMasters()
		.load()
		.catch(() => undefined)
	if (to.meta.manager && !session.isManager) return { name: "today" }
	if (to.meta.teacher && !session.isTeacher) return { name: session.isManager ? "overview" : "progress" }
	return true
})

router.afterEach((to) => {
	document.title = to.meta.title ? `${to.meta.title} - BB Schedule` : "BB Schedule"
})
