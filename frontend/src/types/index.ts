export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
}

export interface UserInfo {
  email: string
  full_name: string
  permissions: string[]
}

export interface Category {
  id: number
  name: string
  description?: string
}

export interface Supplier {
  id: number
  name: string
  contact_email?: string
  contact_phone?: string
  address?: string
  is_active: boolean
}

export interface Item {
  id: number
  sku: string
  name: string
  description?: string
  barcode?: string
  unit_price: string
  quantity_on_hand: number
  reorder_point: number
  category_id?: number
  supplier_id?: number
  is_active: boolean
  is_low_stock: boolean
}

export interface OrderItem {
  id: number
  item_id: number
  quantity: number
  unit_price: string
}

export type OrderStatus = 'PENDING' | 'CONFIRMED' | 'PROCESSING' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED'
export type OrderType = 'PURCHASE' | 'SALE'

export interface Order {
  id: string
  order_number: string
  order_type: OrderType
  status: OrderStatus
  customer_name?: string
  supplier_id?: number
  total_amount: string
  notes?: string
  created_by: string
  created_at: string
  updated_at: string
  items: OrderItem[]
}

export interface DashboardStats {
  total_items: number
  total_active_items: number
  total_suppliers: number
  total_categories: number
  total_orders: number
  orders_pending: number
  orders_confirmed: number
  orders_processing: number
  orders_shipped: number
  orders_delivered: number
  orders_cancelled: number
  total_stock_value: string
  low_stock_items: number
}

export interface StockLevelItem {
  item_id: number
  sku: string
  name: string
  quantity_on_hand: number
  reorder_point: number
  unit_price: string
  is_low_stock: boolean
}

export interface StockLevelsResponse {
  items: StockLevelItem[]
  total: number
  low_stock_count: number
}

export interface OrderStatsByStatus {
  status: string
  count: number
}

export interface OrderStatsResponse {
  by_status: OrderStatsByStatus[]
  total: number
  period: string
}

export interface LegacyItem {
  id: number
  legacy_sku: string
  product_name: string
  quantity: number
  warehouse_location?: string
  last_updated?: string
  notes?: string
}

export interface Role {
  id: number
  name: string
  description?: string
}

export interface Permission {
  id: number
  name: string
  description?: string
}

export interface AlertEvent {
  event: string
  item_id?: number
  sku?: string
  quantity?: number
  type?: string
  by?: string
  order_id?: string
}
