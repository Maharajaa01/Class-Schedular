/**
 * BB Schedule design tokens.
 *
 * Taken from the academy's printed weekly chart: deep plum headers, a gold accent, and one
 * pastel per subject (see src/lib/subjects.ts). Paper is a faint lilac white so the pastel
 * subject cards stay readable in sunlight on a phone.
 */
/** @type {import('tailwindcss').Config} */
export default {
	content: ["./index.html", "./src/**/*.{vue,ts}"],
	theme: {
		extend: {
			colors: {
				plum: {
					50: "#F6F1FB",
					100: "#ECE2F7",
					200: "#D8C4EE",
					300: "#B998DF",
					400: "#9466C9",
					500: "#7442AE",
					600: "#5B2A86",
					700: "#4A206F",
					800: "#371754",
					900: "#24103A",
				},
				gold: { 50: "#FFF9E6", 100: "#FFEFC2", 300: "#FFD966", 400: "#F9C623", 500: "#E5AE00", 700: "#8F6A00" },
				paper: "#F7F5FB",
				ink: { 400: "#9A93A8", 500: "#6E6780", 600: "#524B63", 700: "#3A3449", 800: "#221D2E" },
			},
			fontFamily: {
				sans: ['"Archivo Variable"', "Archivo", "-apple-system", "system-ui", '"Segoe UI"', "Roboto", "sans-serif"],
			},
			fontSize: {
				"2xs": ["0.75rem", { lineHeight: "1rem" }],
			},
			borderRadius: { panel: "18px", control: "12px" },
			boxShadow: {
				panel: "0 1px 2px rgba(36,16,58,.05), 0 1px 3px rgba(36,16,58,.06)",
				card: "0 6px 16px -6px rgba(36,16,58,.14)",
				pop: "0 24px 48px -12px rgba(36,16,58,.28)",
			},
			keyframes: {
				shimmer: { "100%": { transform: "translateX(100%)" } },
				"sheet-up": { from: { transform: "translateY(100%)" }, to: { transform: "none" } },
				"toast-in": { from: { opacity: "0", transform: "translateY(8px)" }, to: { opacity: "1", transform: "none" } },
				pulsedot: { "0%,100%": { opacity: "1" }, "50%": { opacity: ".35" } },
			},
			animation: {
				shimmer: "shimmer 1.4s infinite",
				"sheet-up": "sheet-up .24s cubic-bezier(.2,.8,.2,1) both",
				"toast-in": "toast-in .18s ease-out both",
				pulsedot: "pulsedot 1.6s ease-in-out infinite",
			},
		},
	},
	plugins: [],
}
