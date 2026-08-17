<template>
  <div class="app-shell" :class="{ 'is-collapsed': collapsed, 'sidebar-open': mobileOpen }">
    <!-- Mobile-only backdrop, closes the off-canvas drawer when tapped -->
    <div
      v-if="mobileOpen"
      class="sidebar-backdrop"
      @click="mobileOpen = false"
    ></div>

    <aside class="sidebar" aria-label="Primary">
      <div class="sidebar-brand">
        <svg class="brand-mark" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <rect x="3" y="3" width="26" height="26" rx="8" fill="#2563eb" />
          <path d="M11 21V11l5 4 5-4v10" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <div class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Primary navigation">
        <router-link
          v-for="item in NAV_ITEMS"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ 'nav-item-active': isActive(item.path) }"
          :title="navLabel(item)"
        >
          <svg class="nav-icon" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path
              :d="ICONS[item.icon] || ICONS.default"
              stroke="currentColor"
              stroke-width="1.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <span class="nav-label">{{ navLabel(item) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <LanguageSwitcher class="sidebar-language" />
        <ProfileMenu
          class="sidebar-profile"
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />

        <button
          class="collapse-toggle"
          type="button"
          @click="toggleCollapsed"
          :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :aria-expanded="!collapsed"
        >
          <svg
            viewBox="0 0 20 20"
            fill="none"
            aria-hidden="true"
            :style="{ transform: collapsed ? 'rotate(180deg)' : 'none' }"
          >
            <path d="M12 4L6 10L12 16" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
          <span class="nav-label">{{ collapsed ? 'Expand' : 'Collapse' }}</span>
        </button>
      </div>
    </aside>

    <div class="app-main">
      <header class="topbar">
        <div class="topbar-main">
          <button
            class="hamburger"
            type="button"
            @click="mobileOpen = !mobileOpen"
            aria-label="Toggle navigation"
            :aria-expanded="mobileOpen"
          >
            <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
              <path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
          </button>
          <h1 class="topbar-title">{{ pageTitle }}</h1>
        </div>
        <div class="topbar-filters">
          <FilterBar />
        </div>
      </header>

      <main class="page">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

// Inline SVG icon paths (20x20 viewBox, stroke-based). Keyed by the `icon`
// field on a NAV_ITEMS entry. `default` is used whenever a nav item points
// at a key that isn't defined here yet (e.g. a route added without an icon).
const ICONS = {
  overview: 'M3 9.5L10 4l7 5.5M5 8.5V16a1 1 0 001 1h2.5v-4a1 1 0 011-1h1a1 1 0 011 1v4H14a1 1 0 001-1V8.5',
  inventory: 'M10 3l6.5 3.5v7L10 17l-6.5-3.5v-7L10 3z M10 3v7 M3.5 6.5L10 10l6.5-3.5 M10 10v7',
  orders: 'M7 3h6a1 1 0 011 1v1h1a1 1 0 011 1v10a1 1 0 01-1 1H5a1 1 0 01-1-1V6a1 1 0 011-1h1V4a1 1 0 011-1zM7 4v2h6V4 M7 10h6 M7 13h4',
  finance: 'M10 3a7 7 0 100 14 7 7 0 000-14zM10 6v8M12.5 8.2c0-1-1-1.7-2.5-1.7S7.5 7.2 7.5 8s.7 1.2 2.5 1.5 2.5.7 2.5 1.5-1 1.7-2.5 1.7-2.5-.7-2.5-1.7',
  demand: 'M3 15l4.5-5 3 3L16 6 M16 6h-4 M16 6v4',
  reports: 'M6 3h5l4 4v10a1 1 0 01-1 1H6a1 1 0 01-1-1V4a1 1 0 011-1zM11 3v4h4M7 11h6M7 14h6M7 8h2',
  // Ready to use for a future /restocking route: box/package with a return arrow.
  restocking: 'M3 7l7-4 7 4-7 4-7-4zM3 7v6l7 4 7-4V7M10 11v6M10 2v3M8 4l2-2 2 2',
  // Fallback used when a NAV_ITEMS entry references an icon key that is missing above.
  default: 'M6 6h.01M10 6h.01M14 6h.01M6 10h.01M10 10h.01M14 10h.01M6 14h.01M10 14h.01M14 14h.01'
}

// Sidebar navigation. This mirrors the routes registered in main.js -- add a
// new entry here whenever a new route is added there so it shows up in the
// sidebar. `labelKey` is looked up via i18n; use `label` instead for a plain
// string when there is no translation yet (see the "Reports" entry below).
//
// Example of adding a new route:
//   { path: '/restocking', label: 'Restocking', icon: 'restocking' }
const NAV_ITEMS = [
  { path: '/', labelKey: 'nav.overview', icon: 'overview' },
  { path: '/inventory', labelKey: 'nav.inventory', icon: 'inventory' },
  { path: '/orders', labelKey: 'nav.orders', icon: 'orders' },
  { path: '/spending', labelKey: 'nav.finance', icon: 'finance' },
  { path: '/demand', labelKey: 'nav.demandForecast', icon: 'demand' },
  { path: '/reports', label: 'Reports', icon: 'reports' },
  { path: '/restocking', label: 'Restocking', icon: 'restocking' }
]

// Key used to persist the collapsed/expanded sidebar preference across reloads.
const SIDEBAR_STORAGE_KEY = 'ui.sidebarCollapsed'

// localStorage access is guarded with try/catch since it can throw in
// private-browsing modes or when storage is disabled entirely.
const readStoredCollapsed = () => {
  try {
    const raw = window.localStorage.getItem(SIDEBAR_STORAGE_KEY)
    return raw === null ? null : raw === 'true'
  } catch (err) {
    return null
  }
}

const writeStoredCollapsed = (value) => {
  try {
    window.localStorage.setItem(SIDEBAR_STORAGE_KEY, String(value))
  } catch (err) {
    // Ignore - persistence is a nice-to-have, not a hard requirement.
  }
}

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()

    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    // --- Sidebar collapse/expand -------------------------------------------------
    const storedCollapsed = readStoredCollapsed()
    // Default to the icon rail on medium/narrow viewports when the user has
    // never made an explicit choice; otherwise honour the stored preference.
    const collapsed = ref(
      storedCollapsed !== null ? storedCollapsed : window.innerWidth <= 1024
    )

    const toggleCollapsed = () => {
      collapsed.value = !collapsed.value
      writeStoredCollapsed(collapsed.value)
    }

    // Keep auto-collapsing on resize, but only while the user hasn't picked
    // an explicit preference (once they toggle it manually, respect that).
    const handleResize = () => {
      if (readStoredCollapsed() === null) {
        collapsed.value = window.innerWidth <= 1024
      }
    }
    window.addEventListener('resize', handleResize)
    onUnmounted(() => window.removeEventListener('resize', handleResize))

    // --- Off-canvas mobile drawer (<=768px) --------------------------------------
    const mobileOpen = ref(false)
    // Close the drawer automatically after navigating to a new page.
    watch(() => route.path, () => { mobileOpen.value = false })

    // --- Active nav / page title ---------------------------------------------------
    // Exact match for '/', prefix match for everything else (so '/inventory/x'
    // still highlights the Inventory item).
    const isActive = (path) => {
      return path === '/' ? route.path === '/' : route.path.startsWith(path)
    }

    const navLabel = (item) => (item.labelKey ? t(item.labelKey) : item.label)

    const pageTitle = computed(() => {
      const match = NAV_ITEMS.find(item => isActive(item.path))
      return match ? navLabel(match) : route.path
    })

    return {
      t,
      NAV_ITEMS,
      ICONS,
      collapsed,
      toggleCollapsed,
      mobileOpen,
      isActive,
      navLabel,
      pageTitle,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ==========================================================================
   Design tokens
   ========================================================================== */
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

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', var(--font);
  background: var(--bg);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

:focus-visible {
  outline: 2px solid var(--blue-500);
  outline-offset: 2px;
}

/* ==========================================================================
   App shell: fixed sidebar + main content column
   ========================================================================== */
.app-shell {
  min-height: 100vh;
}

.sidebar-backdrop {
  display: none;
}

.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-w);
  height: 100vh;
  background: var(--slate-900);
  color: var(--slate-300, #cbd5e1);
  display: flex;
  flex-direction: column;
  z-index: 200;
  transition: width 200ms ease, transform 200ms ease;
  /* Kept visible (not hidden) so the footer dropdowns can extend past the
     rail when collapsed; labels are hidden with display:none instead. */
  overflow: visible;
}

.app-shell.is-collapsed .sidebar {
  width: var(--sidebar-w-collapsed);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-4);
  min-height: var(--topbar-h);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.brand-mark {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
}

.brand-name {
  font-size: var(--text-sm);
  font-weight: 700;
  color: #fff;
  letter-spacing: -0.01em;
  white-space: nowrap;
}

.brand-subtitle {
  font-size: 0.688rem;
  color: var(--slate-400);
  white-space: nowrap;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-3) var(--space-2);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--slate-400);
  text-decoration: none;
  font-weight: 500;
  font-size: var(--text-sm);
  white-space: nowrap;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #fff;
}

.nav-item-active {
  background: var(--blue-600);
  color: #fff;
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.nav-label {
  overflow: hidden;
  text-overflow: ellipsis;
}

.app-shell.is-collapsed .nav-label {
  display: none;
}

.sidebar-footer {
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding: var(--space-3) var(--space-2);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/* ProfileMenu / LanguageSwitcher are separate components with their own
   scoped styles; the selectors below reach their internal (non-scoped-away)
   classes to fit them into the dark sidebar footer and to hide their text
   labels once the rail is collapsed. */
.sidebar-language,
.sidebar-profile {
  width: 100%;
}

.sidebar-language .language-button,
.sidebar-profile .profile-button {
  width: 100%;
}

.app-shell.is-collapsed .sidebar-profile .profile-name,
.app-shell.is-collapsed .sidebar-profile .chevron,
.app-shell.is-collapsed .sidebar-language .language-label,
.app-shell.is-collapsed .sidebar-language .chevron {
  display: none;
}

.app-shell.is-collapsed .sidebar-language .language-button,
.app-shell.is-collapsed .sidebar-profile .profile-button {
  justify-content: center;
}

/* Footer dropdowns: span the sidebar width when expanded, and fly out to the
   right of the icon rail when collapsed so they are never clipped. */
.sidebar .sidebar-language .dropdown-menu,
.sidebar .sidebar-profile .dropdown-menu {
  left: 0;
  right: 0;
  min-width: 0;
}

.app-shell.is-collapsed .sidebar .sidebar-language .dropdown-menu,
.app-shell.is-collapsed .sidebar .sidebar-profile .dropdown-menu {
  left: calc(100% + var(--space-2));
  right: auto;
  bottom: 0;
  min-width: 260px;
}

.collapse-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: var(--radius-sm);
  color: var(--slate-400);
  cursor: pointer;
  font: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
}

.collapse-toggle:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #fff;
}

.collapse-toggle svg {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  transition: transform 200ms ease;
}

.app-shell.is-collapsed .collapse-toggle {
  justify-content: center;
}

/* ==========================================================================
   Main column: sticky top bar + page content
   ========================================================================== */
.app-main {
  margin-left: var(--sidebar-w);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  transition: margin-left 200ms ease;
}

.app-shell.is-collapsed .app-main {
  margin-left: var(--sidebar-w-collapsed);
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4);
  min-height: var(--topbar-h);
  padding: var(--space-2) var(--space-6);
}

.topbar-main {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.topbar-title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.01em;
}

.topbar-filters {
  flex: 1 1 auto;
  display: flex;
  justify-content: flex-end;
}

.hamburger {
  display: none;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text);
  cursor: pointer;
}

.hamburger svg {
  width: 18px;
  height: 18px;
}

.page {
  flex: 1;
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: var(--space-6) var(--space-8);
}

/* ==========================================================================
   Shared component classes (used across views/components)
   ========================================================================== */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--text);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.25rem;
}

.stat-card {
  background: var(--surface);
  padding: 1.25rem;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: #cbd5e1;
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: #ea580c;
}

.stat-card.success .stat-value {
  color: var(--green-600);
}

.stat-card.danger .stat-value {
  color: var(--red-600);
}

.stat-card.info .stat-value {
  color: var(--blue-600);
}

.card {
  background: var(--surface);
  border-radius: var(--radius-lg);
  padding: 1.25rem;
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.025em;
}

.card-body {
  padding-top: var(--space-1);
}

.table-container {
  overflow: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--slate-50);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

thead th {
  position: sticky;
  top: 0;
  background: var(--slate-50);
  z-index: 1;
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: #475569;
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--slate-100);
  color: var(--slate-700);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--slate-50);
}

.table-zebra tbody tr:nth-child(even) {
  background: var(--slate-50);
}

.table-zebra tbody tr:hover {
  background: var(--slate-100);
}

.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: #d1fae5;
  color: #065f46;
}

.badge.warning {
  background: #fed7aa;
  color: #92400e;
}

.badge.danger {
  background: #fecaca;
  color: #991b1b;
}

.badge.info {
  background: #dbeafe;
  color: #1e40af;
}

.badge.increasing {
  background: #d1fae5;
  color: #065f46;
}

.badge.decreasing {
  background: #fecaca;
  color: #991b1b;
}

.badge.stable {
  background: #e0e7ff;
  color: #3730a3;
}

.badge.high {
  background: #fecaca;
  color: #991b1b;
}

.badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.badge.low {
  background: #dbeafe;
  color: #1e40af;
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-4);
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  font-weight: 500;
  font-family: inherit;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: var(--primary);
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-secondary {
  background: var(--surface);
  color: var(--text);
  border-color: var(--border);
}

.btn-secondary:hover:not(:disabled) {
  background: var(--slate-50);
  border-color: #cbd5e1;
}

.btn-ghost {
  background: transparent;
  color: var(--text-muted);
}

.btn-ghost:hover:not(:disabled) {
  background: var(--slate-100);
  color: var(--text);
}

.btn-sm {
  height: 30px;
  padding: 0 var(--space-3);
  font-size: var(--text-xs);
}

.btn-icon {
  width: 36px;
  height: 36px;
  padding: 0;
  flex-shrink: 0;
}

/* Forms */
.input,
.select {
  height: 36px;
  padding: 0 var(--space-3);
  border: 1px solid #cbd5e1;
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  color: var(--text);
  background: var(--surface);
  font-family: inherit;
}

.input:hover,
.select:hover {
  border-color: var(--slate-400);
}

.input:focus,
.select:focus {
  outline: none;
  border-color: var(--blue-500);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding: var(--space-8);
  color: var(--text-muted);
  text-align: center;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--text-muted);
  font-size: var(--text-base);
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: 1rem;
  border-radius: var(--radius-md);
  margin: 1rem 0;
  font-size: var(--text-base);
}

/* ==========================================================================
   Responsive: icon rail + off-canvas drawer
   ========================================================================== */
@media (max-width: 768px) {
  .app-main {
    margin-left: 0;
  }

  .sidebar {
    width: var(--sidebar-w) !important;
    transform: translateX(-100%);
    box-shadow: var(--shadow-md);
  }

  .app-shell.sidebar-open .sidebar {
    transform: translateX(0);
  }

  /* When the drawer is open on mobile always show full labels/icons,
     regardless of the desktop collapsed preference. */
  .app-shell.sidebar-open.is-collapsed .nav-label,
  .app-shell.sidebar-open .sidebar-profile .profile-name,
  .app-shell.sidebar-open .sidebar-profile .chevron,
  .app-shell.sidebar-open .sidebar-language .language-label,
  .app-shell.sidebar-open .sidebar-language .chevron {
    display: inline-block;
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.5);
    z-index: 190;
  }

  .hamburger {
    display: inline-flex;
  }

  .topbar-filters {
    flex-basis: 100%;
    justify-content: flex-start;
  }
}

@media (min-width: 769px) and (max-width: 1024px) {
  .topbar-filters {
    flex-basis: 100%;
    justify-content: flex-start;
  }
}
</style>
