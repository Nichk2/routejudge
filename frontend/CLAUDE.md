# RouteJudge Frontend — Context & Conventions

This project is being built **step by step, in explicit prompts** — don't get ahead of what's been asked (e.g. don't build a page's real content when only its route/layout was requested).

## Stack

React 19 · TypeScript (strict — `verbatimModuleSyntax`, `erasableSyntaxOnly`, `noUnusedLocals`) · Vite 8 (rolldown) · Tailwind v4 (`@theme`, CSS-first config) · react-router-dom v7 · Zustand · GSAP + `@gsap/react` · Apache ECharts (tree-shaken) · i18next + react-i18next · lucide-react · axios.

Verify before calling any frontend task done:
```
npx tsc --noEmit && npx oxlint src && npx vite build
```

## Folder structure — feature folders under `pages/`

Each route gets its own folder under `src/pages/`: `pages/Stats/Stats.tsx`, not `pages/Stats.tsx`. Anything used **only** by that page lives inside it — `pages/Stats/components/StatsCards.tsx`, `pages/History/components/HistoryTable.tsx`. A page-local `hooks/` folder is fine too if one shows up. Each page folder has a one-line `index.ts` barrel (`export { Stats } from './Stats';`) so `App.tsx`'s `import('./pages/Stats')` doesn't need to know the internal layout.

`src/components/ui/` and `src/components/layout/` stay where they are — they're genuinely global (used by every page / the app shell), not page-specific. The test for "does this belong in a page folder or in the global `components/`" is simple: **is it imported from more than one page?** If yes, global. If no, colocate it.

Path alias: `@/` maps to `src/` (configured in both `vite.config.ts` and `tsconfig.app.json`) — use it for anything crossing out of the current page folder (`@/components/ui`, `@/hooks/useStats`, `@/utils/formatters`, `@/types`). Same-folder or same-page imports stay relative (`./components/StatsCards`, `./Stats`) — the alias exists so page-local files don't accumulate `../../../` as folders get deeper, not to replace every relative import.

## Language & i18n

All user-facing copy goes through `react-i18next` — **never hardcode display text** in a component. Add the string to all three locale files (`src/i18n/locales/{pt,en,zh}.json`) and read it with `useTranslation()`'s `t()`. `pt` (Portuguese) is the fallback/default language.

- Utility functions that produce locale-dependent output (`formatDifficulty`, `formatDate`) take `t`/read `i18n.language` explicitly rather than hiding the dependency — if you memoize a value derived from one, put `t` (not `i18n.language`) in the dependency array, since `t`'s reference changes on language switch and `i18n.language` alone isn't visible to the linter as "used".
- Non-component code (api client, hooks, the Zustand store) that needs a translated string uses the `i18next` singleton directly: `import i18n from 'i18next'; i18n.t('messages.x')`.
- Data (like `NAV_ITEMS`) stores **translation keys**, not literal strings — resolve with `t()` at render time so a language switch updates it live.

## Design system — three token layers (`src/index.css`)

1. **Primitive** — Tailwind's default palette (indigo, emerald, amber, rose, slate).
2. **Semantic** — `primary/success/warning/danger/neutral` (50–900), each aliasing a primitive.
3. **Component** — one CSS var per color *usage* per component (`--color-badge-hard-bg`, `--color-button-primary-bg-hover`, ...), each aliasing the semantic layer by default.

**Rule: components use only layer-3 classes** (`bg-badge-hard-bg`), never a raw Tailwind color (`bg-rose-100`) or even a semantic one (`bg-danger-100`) directly. Adding a new component with color needs new layer-3 vars in `index.css` first — this is the pattern, not an exception.

`src/styles/tokens.ts` is a hand-kept JS mirror (hex values) of the semantic scales, for consumers that can't read CSS vars (chart libraries, canvas). Keep it in sync by hand when `index.css` changes.

## Design system — typography, radius, spacing (`src/index.css`)

Same pattern as the color layers, one level: each is named **by role**, aliasing Tailwind's default scale (not a new number) — `--text-body: var(--text-sm)`, `--radius-control: var(--radius-lg)`, etc. Nothing looks different from adding these; they exist so a new component reaches for the role instead of re-deciding between `text-sm`/`text-base` or `rounded-lg`/`rounded-xl` each time.

- **Typography**: `text-caption` (meta/footer/badge text) · `text-body` (default UI text — the common case) · `text-body-lg` (input/select text) · `text-heading-sm` (card titles) · `text-heading` / `text-heading-lg` (page title, mobile/desktop) · `text-stat` (big numeric figures).
- **Radius**: `rounded-compact` (small controls: icon buttons, skeleton blocks) · `rounded-control` (buttons, inputs, selects, nav rows) · `rounded-surface` (cards, tables, panels). `rounded-full` stays literal — it's already unambiguous (pills/circles).
- **Spacing**: only for values that recur as a *pattern*, not every padding number in the app — `gap-tight` (icon-to-label gaps), `gap-default` (list/filter rows), `p-card` (Card's own padding), `gap-section` (space between stacked page sections). A one-off layout gap that doesn't repeat elsewhere stays a plain numeric utility (`gap-4`, `p-2`) — don't invent a role for it.

**Rule**: when building a new `ui/`/`layout/` component, reach for these roles first; fall back to a raw Tailwind utility only when nothing here fits, and consider whether the gap is itself worth naming.

## Component conventions (`src/components/ui/`)

- `forwardRef` whenever a consumer might need the DOM node (`Button`, `Input`).
- `cn()` (`src/utils/cn.ts`) for class merging — no external classnames lib.
- Variants are `Record<Variant, string>` maps, not conditionals.
- Extend the native element's props (`ButtonHTMLAttributes<HTMLButtonElement>`, etc.) instead of re-declaring `onClick` etc.
- Every new `ui/` component gets exported from `src/components/ui/index.ts`.

## Motion (`src/lib/motion.ts`, `src/hooks/useInteractiveScale.ts`)

- `EASE`/`DURATION` tokens and `prefersReducedMotion()` live in `lib/motion.ts` — pull from there, don't hardcode numbers.
- Simple hover/press feedback (scale, lift, nudge) → `useInteractiveScale` hook, not a hand-rolled `gsap.to` in the component.
- Anything with a dependency-driven timeline (drawer open/close, page transitions) → `useGSAP` from `@gsap/react` (handles cleanup under StrictMode).
- **Gotcha, worth re-reading before animating a responsive element**: if an element's `transform` is also controlled by a responsive Tailwind class (e.g. `md:translate-x-0`), a GSAP tween setting an inline `transform` will win at *every* breakpoint, breaking the desktop layout. Scope the tween with `gsap.matchMedia()` to the breakpoint it should actually run at (see `Sidebar.tsx`'s drawer animation for the reference implementation).

## Data layer — don't duplicate state

- **Zustand (`useAppStore`) is for cross-page session state only**: current query, last route result, last query id. It is *not* a general-purpose cache.
- **`useQuery`/`useMutation`/`useStats`/`useFeedback`** (`src/hooks/`) are for component-local fetch/mutate, with a shared SWR-style cache inside `useQuery.ts`.
- We already made the mistake of having both a Zustand `stats` slice and a `useStats()` hook fetch the same endpoint independently — they drifted. Before adding a new piece of server data, decide once whether it's session-wide (store) or fetched-where-needed (hook), not both.
- All API errors normalize to `ApiError` (`src/api/client.ts`) — UI code should never see a raw `AxiosError`.
- `src/api/endpoints.ts` is the single source of truth for route paths.

## Charts

**Load the `dataviz` skill before writing any chart code** — it's not optional, it's the house style (form selection, color rules, mark specs, accessibility).

- Import ECharts only through `src/lib/echarts.ts` (tree-shaken registration). Never `import * as echarts from 'echarts'` directly — pulls in the full ~3MB bundle instead of ~1MB.
- `DIFFICULTY_CHART_COLORS` uses the 600-step (not the Badge's 100/300/700 tint) — a solid chart mark needs ≥3:1 contrast on white; a badge's light-tint background doesn't.
- **Known accessibility caveat**: the danger↔success (red↔green) pair fails the colorblind-separation check (deuteranopia) — inherent to that hue pair, not fixable by re-stepping. Mitigation: any chart using these colors must also direct-label each segment/bar with its category name — never rely on color alone for identity.
- Heavy chart pages are lazy-loaded (`React.lazy`) at the route level so the ECharts bundle doesn't load for pages that don't chart anything.

## Loading states — lazy loading & skeletons

**Lazy loading is per-route by default, not per-component.** Every page in `App.tsx` is `React.lazy()`-ed — that's the strategic boundary: it's what keeps a heavy one-off dependency (ECharts, ~580KB) out of the main bundle and loading only when its page is actually visited. Add new pages the same way. Don't reach for component-level lazy-loading inside a page unless that page has its own genuinely optional, heavy sub-feature (a modal, a rarely-opened panel) — splitting further than the route boundary for no reason just adds waterfalls.

**Any data-loading state above the ~400ms Doherty threshold gets a skeleton that matches the final layout — never a bare spinner.** A centered `Spinner` shifts layout the instant real content arrives and gives the reader nothing to anchor on; a skeleton in the exact shape of the final cards/table/chart doesn't. Concretely:
- The shared primitive is `Skeleton` (`components/ui/Skeleton.tsx`) — every loading placeholder composes it (`variant="text"` for a line, `"circle"` for an avatar/donut, default `"rect"` for a block), never a hand-rolled `animate-pulse` div.
- A component that renders server data takes that data as `T | null` and renders its own skeleton version (matching its own real layout) when it's `null` — see `StatsCards`, `DistributionChart`, `CostSavings` for the pattern. The page composing them (`Stats.tsx`) doesn't gate on one big loading flag; it just passes `stats` through and lets each piece decide.
- `Table` already does this via `isLoading`/`skeletonRows` — reuse that, don't build a second table-skeleton pattern.
- This pairs with `useQuery`'s stale-while-revalidate behavior: `isLoading` (skeleton-worthy) is only true on a cold load with zero cached data; a background revalidation keeps showing the real content, never a skeleton flash.

## Routing (`src/routes/navigation.ts`)

`NAV_ITEMS` is the single source of truth for the Sidebar's links *and* the Header's page title/subtitle (`Layout.tsx` looks up the active item by path). Add a new route there — not by hardcoding a title in a page component.

## The most relevant UX laws for this app

Not a generic checklist — these are tied to actual decisions already made here, and should keep guiding new ones:

- **Fitts's Law** — interactive targets stay comfortably tappable; hover/press feedback (`useInteractiveScale`) reinforces the target, doesn't replace adequate size.
- **Hick's Law** — keep the Sidebar's choice count small (5 items); if filters get added, one row, not scattered controls.
- **Jakob's Law** — don't invent unfamiliar interaction patterns (hamburger for mobile nav, avatar top-right, sidebar-left) when a standard one exists.
- **Miller's Law (7±2)** — from the `dataviz` skill: past ~7 categorical classes, it becomes a table, not more colors.
- **Doherty Threshold (~400ms)** — the reason `useQuery` is stale-while-revalidate and holds the previous render during refetch instead of showing a skeleton/blank state.
- **Von Restorff Effect / "emphasis"** — also from `dataviz`: highlight the one series that's the point, gray the rest, rather than coloring everything equally loud.
- **Postel's Law** — be liberal in what the API client accepts (any backend error shape normalizes to one `ApiError`), strict in what components can assume (`ApiError.message` is always a safe, translated-ready string).

## Backend changes

**Never edit anything under `backend/` without presenting the exact change and getting explicit confirmation first.** This holds even for a change the frontend clearly needs (e.g. the `query_id` fix) — propose it, wait for a yes.
