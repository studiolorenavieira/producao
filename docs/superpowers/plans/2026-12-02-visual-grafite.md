# Visual Grafite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reskin the whole Gestão de Produção app to the "Grafite" direction without changing behavior, shipped first at `/novo/`.

**Architecture:** `novo/index.html` is a copy of `index.html` with a new `<style>` theme (same CSS variable names, new values), the top nav replaced by a collapsible left sidebar using the same `.nb` + `P('page')` mechanism, and emojis stripped. A Playwright smoke script mocks Supabase so every page renders with no JS errors.

**Tech Stack:** single HTML file, vanilla JS, Supabase REST, GitHub Pages; Playwright (Python) for the smoke test.

**Spec:** `docs/superpowers/specs/2026-12-02-visual-grafite-design.md`

## Global Constraints

- Palette: bg #111113, s1 #18181B, s2 #1F1F23, s3 #27272A, borders rgba(255,255,255,.07); text #EDEDEF / #A1A1AA / #8B8B94; accent #D4B24C.
- Fonts: Geist (UI), Geist Mono (numbers, refs). Weights 400/500/600 only.
- No uppercase tracked labels, no emojis in UI.
- Primary button: #EDEDEF background, #111113 text.
- Sidebar 240px open / 64px collapsed, state in `localStorage['lv_menu']`; mobile (≤640px) keeps the horizontal tab bar.
- No change to any `db()` call, query, calculation or element id used by JS.

## Review Focus

- Every page id (`dash, cortes, faccoes, acabamentos, pagamentos, relatorios, lancamentos, kanban`) still opens and highlights its menu item.
- Modals (`.mo`) still open above the sidebar.
- Login screen still covers the app before login.
- Phone width: no horizontal page scroll; menu reachable.
- localStorage unavailable (private mode) must not break load.

---

### Task 1: Theme + sidebar + emoji cleanup in `novo/index.html`

**Files:**
- Create: `novo/index.html` (copy of `index.html`)
- Create: `tests/smoke.py`

- [ ] **Step 1:** Write `tests/smoke.py`: Playwright loads a file path given as argv[1], routes `**/rest/v1/**` → `[]` and `**/auth/v1/token**` → `{"access_token":"x"}`, logs in, calls `P(page)` for each page id, asserts no `pageerror`, asserts `#pg-<page>` visible and exactly one `.side .nb.active`, saves screenshots to `/tmp/shots/`.
- [ ] **Step 2:** Run against `novo/index.html` before edits → FAIL (no `.side`).
- [ ] **Step 3:** Copy and edit: new `:root` values, Geist fonts, weights 700/800→600/500, uppercase/letter-spacing removed from `.sl .fi label th .gh-t`, kanban column colors toned to palette; replace `.topbar` nav with `<aside class="side">` (groups Produção: Dashboard, Cortes, Facções, Acabamento, Kanban; Gestão: Pagamentos, Relatórios, Lançamentos) with stroke icons, collapse button `toggleMenu()`; strip emojis from markup and JS strings (keep ✕ close glyph).
- [ ] **Step 4:** Run smoke → PASS; inspect screenshots desktop + 390px.
- [ ] **Step 5:** Commit and push to `main` (only adds `/novo/`, main page untouched).
