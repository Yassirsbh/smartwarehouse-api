import { apiFetch } from './client'
import type { Order, OrderType } from '../types'

export interface CreateOrderBody {
  order_type: OrderType
  customer_name?: string
  supplier_id?: number
  notes?: string
  items: { item_id: number; quantity: number }[]
}

export const ordersApi = {
  list: (params?: { skip?: number; limit?: number; status_filter?: string }) => {
    const qs = new URLSearchParams()
    if (params?.skip !== undefined) qs.set('skip', String(params.skip))
    if (params?.limit !== undefined) qs.set('limit', String(params.limit))
    if (params?.status_filter) qs.set('status_filter', params.status_filter)
    const query = qs.toString()
    return apiFetch<Order[]>(`/orders${query ? `?${query}` : ''}`)
  },

  get: (id: string) => apiFetch<Order>(`/orders/${id}`),

  create: (body: CreateOrderBody) =>
    apiFetch<Order>('/orders/', { method: 'POST', body: JSON.stringify(body) }),

  update: (id: string, body: { customer_name?: string; notes?: string }) =>
    apiFetch<Order>(`/orders/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  confirm: (id: string) => apiFetch<Order>(`/orders/${id}/confirm`, { method: 'POST' }),
  process: (id: string) => apiFetch<Order>(`/orders/${id}/process`, { method: 'POST' }),
  ship: (id: string) => apiFetch<Order>(`/orders/${id}/ship`, { method: 'POST' }),
  deliver: (id: string) => apiFetch<Order>(`/orders/${id}/deliver`, { method: 'POST' }),
  cancel: (id: string) => apiFetch<Order>(`/orders/${id}/cancel`, { method: 'POST' }),
}
