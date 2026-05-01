import { apiFetch } from './client'
import type { Item, Category, Supplier } from '../types'

export const itemsApi = {
  list: (params?: { skip?: number; limit?: number; category_id?: number; supplier_id?: number; low_stock?: boolean }) => {
    const qs = new URLSearchParams()
    if (params?.skip !== undefined) qs.set('skip', String(params.skip))
    if (params?.limit !== undefined) qs.set('limit', String(params.limit))
    if (params?.category_id !== undefined) qs.set('category_id', String(params.category_id))
    if (params?.supplier_id !== undefined) qs.set('supplier_id', String(params.supplier_id))
    if (params?.low_stock) qs.set('low_stock', 'true')
    const query = qs.toString()
    return apiFetch<Item[]>(`/items${query ? `?${query}` : ''}`)
  },

  get: (id: number) => apiFetch<Item>(`/items/${id}`),

  create: (body: Partial<Item>) =>
    apiFetch<Item>('/items/', { method: 'POST', body: JSON.stringify(body) }),

  update: (id: number, body: Partial<Item>) =>
    apiFetch<Item>(`/items/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  remove: (id: number) => apiFetch<void>(`/items/${id}`, { method: 'DELETE' }),

  barcodeScan: (id: number, body: { quantity: number; movement_type: string; notes?: string }) =>
    apiFetch<Item>(`/items/${id}/barcode-scan`, { method: 'POST', body: JSON.stringify(body) }),
}

export const categoriesApi = {
  list: (params?: { skip?: number; limit?: number }) => {
    const qs = new URLSearchParams()
    if (params?.skip !== undefined) qs.set('skip', String(params.skip))
    if (params?.limit !== undefined) qs.set('limit', String(params.limit))
    const query = qs.toString()
    return apiFetch<Category[]>(`/categories${query ? `?${query}` : ''}`)
  },

  get: (id: number) => apiFetch<Category>(`/categories/${id}`),

  create: (body: Partial<Category>) =>
    apiFetch<Category>('/categories/', { method: 'POST', body: JSON.stringify(body) }),

  update: (id: number, body: Partial<Category>) =>
    apiFetch<Category>(`/categories/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  remove: (id: number) => apiFetch<void>(`/categories/${id}`, { method: 'DELETE' }),
}

export const suppliersApi = {
  list: (params?: { skip?: number; limit?: number; active_only?: boolean }) => {
    const qs = new URLSearchParams()
    if (params?.skip !== undefined) qs.set('skip', String(params.skip))
    if (params?.limit !== undefined) qs.set('limit', String(params.limit))
    if (params?.active_only) qs.set('active_only', 'true')
    const query = qs.toString()
    return apiFetch<Supplier[]>(`/suppliers${query ? `?${query}` : ''}`)
  },

  get: (id: number) => apiFetch<Supplier>(`/suppliers/${id}`),

  create: (body: Partial<Supplier>) =>
    apiFetch<Supplier>('/suppliers/', { method: 'POST', body: JSON.stringify(body) }),

  update: (id: number, body: Partial<Supplier>) =>
    apiFetch<Supplier>(`/suppliers/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  remove: (id: number) => apiFetch<void>(`/suppliers/${id}`, { method: 'DELETE' }),
}
