import { BookOpenCheck, CalendarDays, CalendarRange, Grid3x3, LayoutDashboard, Library, MoreHorizontal, Settings2, Sun } from "lucide-vue-next"
import type { Component } from "vue"
import type { RouteLocationNormalizedLoaded } from "vue-router"

export interface NavItem {
	key: string
	label: string
	to: string
	icon: Component
}
export interface NavGroup {
	title: string
	items: NavItem[]
}

export function navFor(teacher: boolean, manager: boolean): NavGroup[] {
	const groups: NavGroup[] = []
	const mine: NavItem[] = []
	if (teacher) {
		mine.push(
			{ key: "today", label: "Today", to: "/", icon: Sun },
			{ key: "week", label: "My week", to: "/week", icon: CalendarDays },
		)
	}
	mine.push({ key: "progress", label: "Syllabus progress", to: "/progress", icon: BookOpenCheck })
	groups.push({ title: teacher ? "My classes" : "Classes", items: mine })

	const academy: NavItem[] = [{ key: "chart", label: manager ? "Weekly planner" : "Weekly chart", to: "/chart", icon: Grid3x3 }]
	if (manager) {
		academy.push(
			{ key: "overview", label: "Daily overview", to: "/overview", icon: LayoutDashboard },
			{ key: "syllabus", label: "Syllabus", to: "/syllabus", icon: Library },
			{ key: "setup", label: "Batches & subjects", to: "/setup", icon: Settings2 },
		)
	}
	groups.push({ title: "Academy", items: academy })
	return groups
}

/** Bottom tab bar on phones: the most-used places, plus More. */
export function tabsFor(teacher: boolean, manager: boolean): NavItem[] {
	const tabs: NavItem[] = []
	if (teacher) tabs.push({ key: "today", label: "Today", to: "/", icon: Sun })
	if (manager) tabs.push({ key: "overview", label: "Overview", to: "/overview", icon: LayoutDashboard })
	if (teacher) tabs.push({ key: "week", label: "Week", to: "/week", icon: CalendarRange })
	tabs.push({ key: "progress", label: "Progress", to: "/progress", icon: BookOpenCheck })
	tabs.push({ key: "chart", label: manager ? "Planner" : "Chart", to: "/chart", icon: Grid3x3 })
	// at most five tabs; everything else is reachable from More
	return [...tabs.slice(0, 4), { key: "more", label: "More", to: "/more", icon: MoreHorizontal }]
}

export function activeKey(route: RouteLocationNormalizedLoaded): string {
	return (route.meta.nav as string | undefined) || String(route.name || "")
}
