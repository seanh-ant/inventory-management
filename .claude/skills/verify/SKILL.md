---
name: verify
description: Build, launch and drive this app end-to-end (Vite client + FastAPI server) to observe a change working in the browser.
---

# Verify (project recipe)

## Build / launch
- Backend: `cd server && uv run python main.py` (port 8001). If another session already
  owns 8001, reuse it - the client hard-codes `http://localhost:8001/api`.
- Client build check: `cd client && npx vite build` (in a git worktree, symlink
  `client/node_modules` from the main checkout first).
- Client dev server: `cd client && npx vite --port <free port> --strictPort --host 127.0.0.1`
  (port 3000 is the default; use another port when 3000 is taken). Binding a port may be
  blocked by the sandbox - rerun outside the sandbox if you see `listen EPERM`.

## Drive (Playwright MCP tools)
- Routes: `/`, `/inventory`, `/orders`, `/spending`, `/demand`, `/reports`
  (add new ones from `client/src/main.js`).
- Snapshots of `/inventory` and `/orders` are very large (hundreds of rows) - prefer
  `browser_take_screenshot` or a small `browser_evaluate` that returns a compact object.
- Filters: change the Location `<select>` (2nd combobox in the top bar) to `Tokyo`;
  `/orders` heading changes from "All Orders (250)" to "All Orders (88)"; reset button
  becomes enabled.
- Modals: clicking a `tbody tr` on `/inventory` opens "Inventory Item Details";
  close via `button[aria-label="Close"]`.
- Sidebar: "Collapse sidebar" button toggles the rail; state stored in
  `localStorage['ui.sidebarCollapsed']` and survives reload.

## Known noise
- `GET /api/tasks` 404 and a Vue warning about `PurchaseOrderModal` on the dashboard are
  pre-existing and unrelated to layout changes.
