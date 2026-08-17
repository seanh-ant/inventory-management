<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { formatCurrency } from '../utils/currency'

const budget = ref(50000)

const recommendations = ref([])
const totals = ref({ budget: 0, total_cost: 0, remaining: 0 })

const loading = ref(false)
const error = ref(null)

const submitting = ref(false)
const submitError = ref(null)
const order = ref(null)

// Debounce API calls while the user drags the budget slider so we don't
// fire a request per pixel of movement.
let debounceTimer = null
const DEBOUNCE_MS = 300

const loadRecommendations = async () => {
  loading.value = true
  error.value = null
  try {
    const data = await api.getRestockingRecommendations(budget.value)
    recommendations.value = data.items || []
    totals.value = data.totals || { budget: budget.value, total_cost: 0, remaining: budget.value }
  } catch (err) {
    error.value = 'Failed to load restocking recommendations'
    console.error(err)
  } finally {
    loading.value = false
  }
}

watch(budget, () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
})

const itemCount = computed(() => recommendations.value.length)

const formattedBudget = computed(() => formatCurrency(budget.value))
const formattedTotalCost = computed(() => formatCurrency(totals.value.total_cost || 0))
const formattedRemaining = computed(() => formatCurrency(totals.value.remaining || 0))

const canPlaceOrder = computed(() => {
  return !loading.value && !submitting.value && recommendations.value.length > 0
})

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
}

const placeOrder = async () => {
  if (!canPlaceOrder.value) return
  submitting.value = true
  submitError.value = null
  try {
    // Greedy plan already produced by the backend: recommendations are
    // ranked by demand gap and trimmed to fit the budget, so we submit the
    // recommended quantity for every item currently shown.
    const payload = {
      budget: budget.value,
      items: recommendations.value.map(r => ({ sku: r.sku, quantity: r.recommended_qty }))
    }
    order.value = await api.createRestockOrder(payload)
  } catch (err) {
    submitError.value = 'Failed to place restock order'
    console.error(err)
  } finally {
    submitting.value = false
  }
}

const startNewOrder = () => {
  order.value = null
  submitError.value = null
  loadRecommendations()
}

const orderTotalCost = computed(() => order.value ? formatCurrency(order.value.total_cost) : '')
const orderCreatedAt = computed(() => order.value ? formatDate(order.value.created_at) : '')

onMounted(() => loadRecommendations())
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking</h2>
      <p>Budget-constrained restock recommendations ranked by demand gap (forecast minus current stock)</p>
    </div>

    <!-- Success panel replaces the working view once an order has been placed -->
    <div v-if="order" class="card success-panel" data-testid="order-success">
      <div class="card-header">
        <h3 class="card-title">Restock Order Placed</h3>
        <button class="btn btn-secondary" data-testid="new-order-btn" @click="startNewOrder">
          Start new order
        </button>
      </div>
      <div class="stats-grid">
        <div class="stat-card success">
          <div class="stat-label">Order ID</div>
          <div class="stat-value order-id" data-testid="order-id">{{ order.id }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Created</div>
          <div class="stat-value small">{{ orderCreatedAt }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Status</div>
          <div class="stat-value small">{{ order.status }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">Total Cost</div>
          <div class="stat-value small">{{ orderTotalCost }}</div>
        </div>
      </div>

      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Item</th>
              <th>Warehouse</th>
              <th>Quantity</th>
              <th>Unit Cost</th>
              <th>Line Total</th>
              <th>Lead Time</th>
              <th>Expected Delivery</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="line in order.items" :key="line.sku">
              <td><strong>{{ line.sku }}</strong></td>
              <td>{{ line.name }}</td>
              <td>{{ line.warehouse }}</td>
              <td>{{ line.quantity }}</td>
              <td>{{ formatCurrency(line.unit_cost) }}</td>
              <td>{{ formatCurrency(line.line_total) }}</td>
              <td>{{ line.lead_time_days }} days</td>
              <td>{{ formatDate(line.expected_delivery) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Working view: budget control + recommendations -->
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">Budget</h3>
        </div>
        <div class="budget-control">
          <input
            type="range"
            min="0"
            max="250000"
            step="1000"
            v-model.number="budget"
            data-testid="budget-slider"
            class="budget-slider"
          />
          <span class="budget-value" data-testid="budget-value">{{ formattedBudget }}</span>
        </div>
      </div>

      <div v-if="loading" class="loading">Loading recommendations...</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else>
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-label">Budget</div>
            <div class="stat-value small">{{ formattedBudget }}</div>
          </div>
          <div class="stat-card info">
            <div class="stat-label">Total Cost</div>
            <div class="stat-value small" data-testid="total-cost">{{ formattedTotalCost }}</div>
          </div>
          <div class="stat-card success">
            <div class="stat-label">Remaining</div>
            <div class="stat-value small" data-testid="remaining-budget">{{ formattedRemaining }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Recommended Items</div>
            <div class="stat-value">{{ itemCount }}</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Recommendations ({{ itemCount }})</h3>
            <button
              class="btn btn-primary"
              data-testid="place-order-btn"
              :disabled="!canPlaceOrder"
              @click="placeOrder"
            >
              {{ submitting ? 'Placing Order...' : 'Place Order' }}
            </button>
          </div>

          <div v-if="submitError" class="error">{{ submitError }}</div>

          <div v-if="recommendations.length === 0" class="empty-state">
            No items fit within this budget. Try increasing the budget slider above.
          </div>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Item</th>
                  <th>Category / Warehouse</th>
                  <th>Current Stock</th>
                  <th>Forecast Demand</th>
                  <th>Gap</th>
                  <th>Recommended Qty</th>
                  <th>Unit Cost</th>
                  <th>Line Total</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in recommendations" :key="item.sku" :data-testid="`rec-row-${item.sku}`">
                  <td><strong>{{ item.sku }}</strong></td>
                  <td>{{ item.name }}</td>
                  <td>{{ item.category }} / {{ item.warehouse }}</td>
                  <td>{{ item.current_stock }}</td>
                  <td>{{ item.forecast_demand }}</td>
                  <td>
                    <span class="badge danger">{{ item.gap }}</span>
                  </td>
                  <td>{{ item.recommended_qty }}</td>
                  <td>{{ formatCurrency(item.unit_cost) }}</td>
                  <td>{{ formatCurrency(item.line_total) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-card {
  margin-bottom: 1.25rem;
}

.budget-control {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.budget-slider {
  flex: 1;
  accent-color: #2563eb;
}

.budget-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  min-width: 110px;
  text-align: right;
}

.stat-value.small {
  font-size: 1.375rem;
}

.order-id {
  font-size: 1.375rem;
  letter-spacing: 0;
}

.empty-state {
  padding: 3rem;
  text-align: center;
  color: #64748b;
  font-size: 0.938rem;
}

.btn {
  padding: 0.5rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: #2563eb;
  color: white;
}

.btn-primary:not(:disabled):hover {
  background: #1d4ed8;
}

.btn-secondary {
  background: white;
  border-color: #e2e8f0;
  color: #334155;
}

.btn-secondary:hover {
  background: #f8fafc;
}

.success-panel .card-header {
  border-bottom-color: #d1fae5;
}
</style>
