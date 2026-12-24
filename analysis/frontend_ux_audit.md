# RouteJudge frontend — UX audit (2026-10-12)

Analysis only; no code changed. Scope: `frontend/src` (React 19, Tailwind v4,
ECharts, i18n EN/PT/ZH) and the backend fields it displays.

## What is already strong (portfolio-worthy as is)

- A real design system: three token layers (primitive → semantic →
  component) with a written rule that components only use layer 3
  (`frontend/CLAUDE.md`). Typography, radius and spacing are named by role.
- Deliberate UX reasoning, documented: Doherty threshold → stale-while-revalidate
  and layout-matching skeletons; Hick/Fitts/Jakob for navigation; reduced-motion
  respected in every GSAP animation.
- Charts follow the dataviz rules, including a documented CVD caveat
  (red↔green) and the mitigation (direct labels).
- Three languages, route-level code splitting, accessible native `<dialog>`.

This is the "engineering-grade frontend" part of the story and can be shown
without changes.

## Where the UI shows numbers that don't mean what they say

Same pattern as the 93%: the interface presents figures that look like
measurements but are constants or proxies.

| # | Where | What it shows | What it actually is |
|---|---|---|---|
| 1 | Dashboard result card | Latency | `TIER_LATENCY_MS` lookup per tier (`backend/routes/route.py:71`), not a measurement |
| 2 | Dashboard result card | — | The model's real confidence (now a true probability) is returned by the API but never displayed |
| 3 | Stats → "Satisfaction rate" | avg rating / 5 as % | With ratings only ever 1 or 5, this is not a satisfaction rate; 13 of 32 rows rated, all 5 |
| 4 | Leaderboard | "Precision", "F1" | Rating-based proxies (`leaderboard_service.py`), labeled with classification-metric names |
| 5 | Stats → "Cost saved" | $ saved | vs. a flat $0.03 GPT-4 rate per query, reconstructed in the frontend |

## The feedback loop (why every rating is 5)

`useFeedbackButtons.ts` maps Yes → 5, No → 1, and Skip sends nothing. So the
1–5 scale only ever receives the extremes, "No" requires an extra step (it
opens a comment box and needs "Send"), and Yes is one click. The result is
the observed data: only 5s. The question is also about the *answer*
("was this helpful?"), while the router's job is the *routing decision*. A
good answer from an over-powered model reads as success.

## Design opportunities (AI-specific, in priority order)

1. **Make the decision legible.** In the result card, show tier + confidence as
   a plain-language cue ("Routed as HARD · model was 92% sure"), with low
   confidence visibly different. Show *why* (classifier vs history override,
   tier floor) instead of the raw `reasoning` string.
2. **Feedback that asks about routing.** Ask "Was this the right model?" with
   too weak / right / overkill. That maps directly to under- and over-routing,
   the two metrics the retune targets, so user feedback becomes eval data.
3. **Honest labels.** Measured latency (the classifier already returns real
   `latency_ms`), rename the leaderboard proxies ("Good-rating rate"), and
   remove or redefine "Satisfaction rate".

Items 1 and 3 are mostly frontend. Item 2 and parts of 3 touch `backend/`
(new feedback field, real latency in the response), so they need diffs
approved first, per `backend/CLAUDE.md`.

## For the case study

- Show the design system and the existing screens as they are (strength).
- If 1–3 are built: a before/after of the result card and the feedback prompt
  is the design chapter. It continues the "numbers that lied" theme from the
  interface side, which no extra chart can do.
