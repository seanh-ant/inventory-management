---
name: frontend-design
description: Redesign a Vue 3 app into a modern SaaS-style interface with a fixed, collapsible left vertical sidebar, design tokens and consistent card-based views.
---

# Frontend Design: SaaS-style shell for a Vue 3 app

A repeatable procedure for turning any Vue 3 (Composition API + Vue Router) app into a
clean SaaS-style interface: left vertical sidebar, slim top bar, token-driven styling and
consistent cards/tables/forms across every view. This is a visual/structural pass only:
routes, data flow, composables, computed properties, charts and modals stay untouched.

Rules of engagement
- Delegate creation/major edits of `.vue` files to the `vue-expert` subagent when the
  project's CLAUDE.md requires it.
- No emojis in the UI. Icons are inline SVG (`stroke="currentColor"`, 20x20 viewBox).
- Do not change router config, API clients, or business logic. Do not rename props/emits.
- Comment any non-obvious logic (e.g. localStorage persistence, nav derivation).

## 1. Audit

1. Find the layout shell: usually `src/App.vue` (header/nav + `<router-view>`), and where
   global CSS lives (App.vue `<style>` without `scoped`, `main.js` imports, `src/styles/`).
2. Find the router: `src/main.js` or `src/router/*.js`. List every route path/name.
3. List views (`src/views/*.vue`) and components (`src/components/*.vue`). For each note:
   page header markup, card/table/badge/button classes used, and any scoped CSS that
   duplicates global classes.
4. Note global helpers already in use (`.card`, `.stat-card`, `.badge`, `.table-container`,
   `.page-header`, `.loading`, `.error`) so views keep working after the shell changes.
5. Note sticky offsets that depend on the old header height (e.g. `top: 70px`) - these
   must be updated when the top nav goes away.

## 2. Layout shell (App.vue)

Structure:
```
<div class="app-shell" :class="{ 'is-collapsed': collapsed }">
  <aside class="sidebar" aria-label="Primary">
    brand (logo mark + name; name hidden when collapsed)
    <nav> nav links (icon + label, active state) </nav>
    footer: language switcher / profile menu / collapse toggle
  </aside>
  <div class="app-main">
    <header class="topbar"> page title | filters/actions slot | right-side actions </header>
    <main class="page"> <router-view /> </main>
  </div>
</div>
```

Sidebar
- `position: fixed; inset: 0 auto 0 0; width: var(--sidebar-w)` (240px expanded, 64px rail).
  Dark surface (`--slate-900`), light text (`--slate-300`), active link `--blue-600` tint.
- Nav items: `router-link` with `.nav-item`, `router-link-active`/exact match for active
  state, `title` attribute so labels appear on hover when collapsed. Icons via a small
  inline SVG map keyed by route path.
- Derive nav from the router where practical so new routes are trivial to add:
  a `NAV_ITEMS = [{ path, labelKey, icon }]` array in App.vue that mirrors the router, or
  `router.options.routes` filtered by `meta.nav`. Fall back to a label from the path when
  no translation exists.
- Collapse toggle: `<button aria-label="Collapse sidebar" :aria-expanded="!collapsed">`.
  Persist `collapsed` in `localStorage` (key like `ui.sidebarCollapsed`) and read it in
  `setup()`; guard `localStorage` access with try/catch.
- Footer: profile/user area (avatar + name + dropdown) and secondary controls
  (language switcher). When collapsed show only the avatar/icon.

Main area
- `.app-main { margin-left: var(--sidebar-w); min-height: 100vh; }` and animate width and
  margin (`transition: 200ms ease`).
- Top bar: `position: sticky; top: 0; height: 56-64px; background: white; border-bottom`.
  Left: page title (from a route->title map or `route.meta.title`). Middle/right: filter
  bar, actions. If the filter bar is wide, place it in a second row under the top bar,
  still sticky (`top: var(--topbar-h)`).
- Content: `.page { padding: 24px 32px; max-width: 1600px; }`.

Responsive
- `<= 1024px`: sidebar defaults to the icon rail.
- `<= 768px`: sidebar becomes an off-canvas drawer (translateX(-100%)) toggled from the
  top bar; `.app-main { margin-left: 0 }`; filter bar wraps.

## 3. Design tokens (global CSS)

Put tokens in the global stylesheet (App.vue non-scoped `<style>` or `src/styles/tokens.css`
imported once from `main.js`). Use them everywhere instead of literal hex.

```css
:root {
  --slate-900:#0f172a; --slate-800:#1e293b; --slate-700:#334155; --slate-500:#64748b;
  --slate-400:#94a3b8; --slate-200:#e2e8f0; --slate-100:#f1f5f9; --slate-50:#f8fafc;
  --blue-600:#2563eb; --blue-500:#3b82f6; --blue-50:#eff6ff;
  --green-600:#059669; --green-100:#d1fae5; --yellow-600:#d97706; --yellow-100:#fef3c7;
  --red-600:#dc2626; --red-100:#fee2e2; --info-600:#1d4ed8; --info-100:#dbeafe;
  --bg:var(--slate-50); --surface:#fff; --border:var(--slate-200);
  --text:var(--slate-900); --text-muted:var(--slate-500); --primary:var(--blue-600);
  --space-1:4px; --space-2:8px; --space-3:12px; --space-4:16px; --space-6:24px; --space-8:32px;
  --radius-sm:6px; --radius-md:8px; --radius-lg:12px;
  --shadow-sm:0 1px 2px rgba(15,23,42,.05); --shadow-md:0 4px 12px rgba(15,23,42,.06);
  --font:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;
  --text-xs:.75rem; --text-sm:.875rem; --text-base:.9375rem; --text-lg:1.125rem;
  --text-xl:1.5rem; --text-2xl:1.875rem;
  --sidebar-w:240px; --sidebar-w-collapsed:64px; --topbar-h:60px;
}
```
Weights: 400 body, 500 nav/labels, 600 headings/table headers, 700 KPI values.

## 4. Shared component classes

Define once globally, reuse in every view (remove per-view duplicates):
- `.card`: white surface, `1px solid var(--border)`, `border-radius: var(--radius-lg)`,
  `padding: 20-24px`, `box-shadow: var(--shadow-sm)`. `.card-header` (flex, title left,
  actions right, bottom border), `.card-title` (600, --text-lg), `.card-body`.
- KPI tile `.stat-card`: label (uppercase --text-xs, muted), value (700, --text-2xl),
  optional delta/subtext, optional colour modifiers `.success/.warning/.danger/.info`.
- Tables: `.table-container { overflow:auto }`, `thead th { position: sticky; top: 0 }`,
  uppercase --text-xs headers on `--slate-50`, row hover `--slate-50`, optional zebra via
  `.table-zebra tbody tr:nth-child(even)`. Numeric columns right-aligned (`.num`).
- Forms: `.input`, `.select` (height 36px, border, radius-sm, focus ring
  `0 0 0 3px rgba(37,99,235,.15)`), `.btn` + `.btn-primary` (blue), `.btn-secondary`
  (white/border), `.btn-ghost` (transparent), `.btn-sm`, `.btn-icon`.
- Badges `.badge` + `.success/.warning/.danger/.info` (soft background, dark text) and
  domain aliases already used by views (e.g. increasing/decreasing/stable, high/medium/low).
- `.empty-state`: centred, muted icon + short message; `.loading`, `.error` retained.
- Grid helpers: `.stats-grid` (auto-fit minmax 220px), `.grid-2`, `.grid-3`.

## 5. Per-view pass (apply to every view and component)

For each file in `views/` and `components/`:
1. Wrap each logical section in `.card` (or `.stat-card`) with a `.card-header`.
2. Replace ad-hoc colours/spacing with tokens; remove scoped CSS now covered globally.
3. Tables use the global table styles; buttons use `.btn*`; statuses use `.badge`.
4. Page header: `h2` title + muted subtitle, consistent margin (`--space-6`).
5. Modals: overlay `rgba(15,23,42,.5)`, panel `.card` at radius-lg, header/body/footer.
6. Keep every `v-if`, `v-for`, `@click`, prop and emit exactly as they were.

Consistency checklist (tick per view)
- [ ] Same card radius/border/shadow  - [ ] Same page-header size/spacing
- [ ] Same table header/row styles     - [ ] Same button variants and sizes
- [ ] Same badge palette               - [ ] Same select/input styling
- [ ] No hard-coded hex left where a token exists  - [ ] No emoji

Accessibility
- Visible focus rings (`:focus-visible { outline: 2px solid var(--blue-500); outline-offset: 2px }`).
- Text on white >= 4.5:1 (use slate-500 or darker for body text; slate-400 only for hints).
- Sidebar toggle has `aria-label` and `aria-expanded`; nav has `aria-label`; icons are
  `aria-hidden="true"` when accompanied by text.
- Interactive rows/buttons are real `<button>`s or have `role`/`tabindex`.

## 6. Verification

1. `cd client && npx vite build` - must succeed with no new warnings about missing assets.
2. Start dev server on a free port (`npx vite --port 3005`) and use Playwright MCP tools:
   visit every route from the router; take a snapshot; confirm sidebar renders, active
   link is highlighted, collapse toggle works and persists across reload, filters still
   change the data, modals open/close, no console errors.
3. Resize to 1024px and 768px and confirm the rail/drawer behaviour.
4. `git diff --stat` - confirm only intended files changed (no router/API/logic edits).
