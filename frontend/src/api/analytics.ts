import { apiFetch } from './client'
import type { DashboardStats, StockLevelsResponse, OrderStatsResponse, LegacyItem, Role, Permission } from '../types'

export const analyticsApi = {
  dashboard: () => apiFetch<DashboardStats>('/analytics/dashboard'),
  stockLevels: (only_low_stock?: boolean) => {
    const qs = only_low_stock ? 'only_low_stock=true' : ''
    return apiFetch<StockLevelsResponse>(`/analytics/stock-levels${qs ? `?${qs}` : ''}`)
  },
  orderStats: (period?: string) => {
    const qs = period ? `period=${period}` : ''
    return apiFetch<OrderStatsResponse>(`/analytics/order-stats${qs ? `?${qs}` : ''}`)
  },
}

export const inventoryApi = {
  listLegacy: (params?: { skip?: number; limit?: number; location?: string; legacy_sku?: string }) => {
    const qs = new URLSearchParams()
    if (params?.skip !== undefined) qs.set('skip', String(params.skip))
    if (params?.limit !== undefined) qs.set('limit', String(params.limit))
    if (params?.location) qs.set('location', params.location)
    if (params?.legacy_sku) qs.set('legacy_sku', params.legacy_sku)
    const query = qs.toString()
    return apiFetch<LegacyItem[]>(`/inventory/legacy${query ? `?${query}` : ''}`)
  },

  getLegacy: (sku: string) => apiFetch<LegacyItem>(`/inventory/legacy/${sku}`),
}

export const rbacApi = {
  listRoles: () => apiFetch<Role[]>('/rbac/roles/'),
  createRole: (body: { name: string; description?: string }) =>
    apiFetch<Role>('/rbac/roles/', { method: 'POST', body: JSON.stringify(body) }),

  listPermissions: () => apiFetch<Permission[]>('/rbac/permissions/'),
  createPermission: (body: { name: string; description?: string }) =>
    apiFetch<Permission>('/rbac/permissions/', { method: 'POST', body: JSON.stringify(body) }),

  assignRole: (email: string, roleName: string) =>
    apiFetch<{ message: string }>(`/rbac/users/${email}/roles/${roleName}`, { method: 'POST' }),

  removeRole: (email: string, roleName: string) =>
    apiFetch<void>(`/rbac/users/${email}/roles/${roleName}`, { method: 'DELETE' }),

  userPermissions: (email: string) =>
    apiFetch<{ email: string; permissions: string[] }>(`/rbac/users/${email}/permissions`),
}
