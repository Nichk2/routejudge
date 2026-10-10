---
name: frontend-component
description: Use when creating a new UI component, page, or feature for the RouteJudge frontend (frontend/), to follow this project's established design-system, motion, i18n, and data-layer conventions consistently instead of re-deriving them each time.
---

# RouteJudge frontend component procedure

Full context lives in `frontend/CLAUDE.md` — read it first if this is a new session. This skill is the step-by-step recipe for adding something new; the CLAUDE.md is the reference for *why*.

## 1. Does it need new design tokens?

If the component introduces a new color usage, add layer-3 CSS vars in `frontend/src/index.css`'s `@theme` block **before** writing the component — aliasing an existing semantic token (`primary/success/warning/danger/neutral`) unless the color is genuinely new to the app. Never reach for a raw Tailwind color class in the component itself.

For typography, radius, and spacing, reach for the existing role tokens first — `text-caption/body/body-lg/heading-sm/heading/heading-lg/stat`, `rounded-compact/control/surface`, `gap-tight/default`, `p-card`, `gap-section` (all in the same `@theme` block). Only fall back to a raw `text-sm`/`rounded-lg`/numeric `gap-*` when none of these roles fit — and if a new pattern would recur across components, add it as a token rather than repeating the raw value.

If it's a **chart**, load the `dataviz` skill now, before writing any chart code — form selection and color rules come from there, not from improvising.

## 2. Build the component

- **Where it lives**: is this used by more than one page? Global primitives go in `frontend/src/components/ui/`; app-shell pieces (nav, header) in `components/layout/`. Used by only one page? It's a feature folder component — `pages/<PageName>/components/<Component>.tsx`, colocated with that page's `<PageName>.tsx`.
- `forwardRef` if a consumer might need the DOM node.
- `cn()` (`utils/cn.ts`) for class merging.
- Variants as `Record<Variant, string>` maps.
- Extend the native element's HTML attributes rather than re-declaring common props.
- New `ui/` components get exported from `components/ui/index.ts`. New pages get a one-line `index.ts` barrel (`export { X } from './X';`).
- Imports crossing out of the current page folder use the `@/` alias (`@/components/ui`, `@/hooks/useStats`); same-page imports stay relative (`./components/StatsCards`).

## 3. Wire motion, if it's interactive

- Simple hover/press feedback → `useInteractiveScale` hook, not a hand-rolled `gsap.to`.
- A dependency-driven timeline (open/close, transitions) → `useGSAP` from `@gsap/react`.
- If the element's `transform` is also controlled by a responsive Tailwind class, scope the GSAP tween with `gsap.matchMedia()` to the breakpoint it should run at — otherwise it wins at every breakpoint.

## 4. i18n every string

No hardcoded display text. Add the key to **all three** `frontend/src/i18n/locales/{pt,en,zh}.json` files, then read it with `useTranslation()`'s `t()` in the component. If a plain utility function (not a component) needs a translated string, use the `i18next` singleton (`import i18n from 'i18next'`) instead of the hook. If a memoized value derives from a translated string, put `t` — not `i18n.language` — in the dependency array.

## 5. Wire data

- Cross-page session state (the current query, the last routed result) → `useAppStore` (Zustand).
- Anything else fetched/mutated → `useQuery`/`useMutation` (or the `useStats`/`useFeedback` wrappers around them).
- Don't fetch the same server data through both the store and a hook — pick one. (This project already had to walk back a duplicated `stats` slice for exactly this reason.)
- All API errors surface as `ApiError` — never handle a raw `AxiosError` in a component.

**Loading state**: if the component renders server data, type that prop as `T | null` and render a skeleton — built from `components/ui/Skeleton.tsx`, shaped like the component's real layout — when it's `null`. Never a bare `Spinner` for a data load; that's reserved for a first-load full-page gate where no partial layout exists yet. Don't gate the whole page behind one loading flag — let each piece decide from its own `null`-or-not data, so a page with 3 cards and a chart shows all 4 skeletons in their final positions at once (see `Stats.tsx` for the reference composition). `Table` already has this via `isLoading`/`skeletonRows` — reuse it.

**Lazy loading**: only at the route level (`App.tsx`'s `React.lazy()` calls) unless this component is a genuinely optional, heavy sub-feature of an already-loaded page (a modal, a rarely-opened panel) — don't split further than that by default.

## 6. Verify before calling it done

```
npx tsc --noEmit && npx oxlint src && npx vite build
```

All three must be clean. For a visual change, start the dev server and check it in a browser if at all possible.

## 7. Never touch `backend/**` along the way

If the component needs a backend change (a new field, a new endpoint), stop and propose the exact change — wait for explicit confirmation before editing anything under `backend/`.
