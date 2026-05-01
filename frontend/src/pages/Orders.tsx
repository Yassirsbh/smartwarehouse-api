import { useEffect, useState } from 'react'
import { Plus, CheckCircle2, Loader2, Truck, PackageCheck, XCircle, ArrowRight } from 'lucide-react'
import { ordersApi } from '../api/orders'
import { itemsApi } from '../api/warehouse'
import type { Order, OrderStatus, Item } from '../types'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'

const statusBadge: Record<OrderStatus, string> = {
  PENDING: 'bg-slate-800 text-slate-300',
  CONFIRMED: 'bg-blue-900/40 text-blue-300',
  PROCESSING: 'bg-amber-900/40 text-amber-300',
  SHIPPED: 'bg-purple-900/40 text-purple-300',
  DELIVERED: 'bg-emerald-900/40 text-emerald-300',
  CANCELLED: 'bg-red-900/40 text-red-300',
}

export function Orders() {
  const [orders, setOrders] = useState<Order[]>([])
  const [items, setItems] = useState<Item[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<OrderStatus | 'ALL'>('ALL')
  const [modal, setModal] = useState<null | 'create' | 'view'>(null)
  const [selected, setSelected] = useState<Order | null>(null)
  const { hasPermission } = useAuth()
  const { showToast } = useToast()

  const loadData = async () => {
    setLoading(true)
    try {
      const [o, it] = await Promise.all([
        ordersApi.list({ limit: 200, status_filter: filter === 'ALL' ? undefined : filter }),
        itemsApi.list({ limit: 200 }),
      ])
      setOrders(o)
      setItems(it)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [filter])

  const transition = async (id: string, action: 'confirm' | 'process' | 'ship' | 'deliver' | 'cancel') => {
    try {
      await ordersApi[action](id)
      showToast(`Order ${action}ed successfully`, 'success')
      loadData()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Action failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">Orders</h2>
          <p className="text-sm text-slate-400">Purchase and sale orders with state machine.</p>
        </div>
        {hasPermission('orders:write') && (
          <button onClick={() => { setSelected(null); setModal('create') }} className="btn-primary">
            <Plus className="w-4 h-4" />
            New Order
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {(['ALL', 'PENDING', 'CONFIRMED', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED'] as const).map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              filter === s
                ? 'bg-primary-600 border-primary-600 text-white'
                : 'bg-slate-900 border-slate-800 text-slate-400 hover:bg-slate-800'
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-500 uppercase bg-slate-900/50 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Order #</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Total</th>
              <th className="px-4 py-3">Created</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {loading ? (
              <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-500">Loading…</td></tr>
            ) : orders.length === 0 ? (
              <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-500">No orders.</td></tr>
            ) : (
              orders.map((o) => (
                <tr key={o.id} className="hover:bg-slate-900/40 transition-colors">
                  <td className="px-4 py-3 font-mono text-slate-300">{o.order_number}</td>
                  <td className="px-4 py-3 text-slate-400">{o.order_type}</td>
                  <td className="px-4 py-3">
                    <span className={`badge ${statusBadge[o.status]}`}>{o.status}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-400">{o.customer_name || '—'}</td>
                  <td className="px-4 py-3 text-slate-200">€{Number(o.total_amount).toFixed(2)}</td>
                  <td className="px-4 py-3 text-slate-500">{new Date(o.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-1">
                      <button onClick={() => { setSelected(o); setModal('view') }} className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400">
                        <ArrowRight className="w-4 h-4" />
                      </button>
                      {o.status === 'PENDING' && hasPermission('orders:confirm') && (
                        <button onClick={() => transition(o.id, 'confirm')} className="p-1.5 rounded-md hover:bg-blue-900/30 text-blue-400" title="Confirm">
                          <CheckCircle2 className="w-4 h-4" />
                        </button>
                      )}
                      {o.status === 'CONFIRMED' && hasPermission('orders:write') && (
                        <button onClick={() => transition(o.id, 'process')} className="p-1.5 rounded-md hover:bg-amber-900/30 text-amber-400" title="Process">
                          <Loader2 className="w-4 h-4" />
                        </button>
                      )}
                      {o.status === 'PROCESSING' && hasPermission('orders:ship') && (
                        <button onClick={() => transition(o.id, 'ship')} className="p-1.5 rounded-md hover:bg-purple-900/30 text-purple-400" title="Ship">
                          <Truck className="w-4 h-4" />
                        </button>
                      )}
                      {o.status === 'SHIPPED' && hasPermission('orders:deliver') && (
                        <button onClick={() => transition(o.id, 'deliver')} className="p-1.5 rounded-md hover:bg-emerald-900/30 text-emerald-400" title="Deliver">
                          <PackageCheck className="w-4 h-4" />
                        </button>
                      )}
                      {['PENDING', 'CONFIRMED', 'PROCESSING', 'SHIPPED'].includes(o.status) && hasPermission('orders:cancel') && (
                        <button onClick={() => transition(o.id, 'cancel')} className="p-1.5 rounded-md hover:bg-red-900/30 text-red-400" title="Cancel">
                          <XCircle className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {modal === 'create' && <OrderCreateModal items={items} onClose={() => setModal(null)} onSave={loadData} />}
      {modal === 'view' && selected && <OrderViewModal order={selected} items={items} onClose={() => setModal(null)} />}
    </div>
  )
}

function OrderCreateModal({ items, onClose, onSave }: { items: Item[]; onClose: () => void; onSave: () => void }) {
  const [type, setType] = useState<'PURCHASE' | 'SALE'>('SALE')
  const [customer, setCustomer] = useState('')
  const [notes, setNotes] = useState('')
  const [lines, setLines] = useState<{ item_id: number; quantity: number }[]>([{ item_id: items[0]?.id || 0, quantity: 1 }])
  const [saving, setSaving] = useState(false)
  const { showToast } = useToast()

  const addLine = () => setLines([...lines, { item_id: items[0]?.id || 0, quantity: 1 }])
  const removeLine = (idx: number) => setLines(lines.filter((_, i) => i !== idx))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await ordersApi.create({ order_type: type, customer_name: customer || undefined, notes: notes || undefined, items: lines.filter((l) => l.item_id && l.quantity > 0) })
      showToast('Order created successfully', 'success')
      onSave()
      onClose()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create order', 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-slate-900 border border-slate-800 rounded-xl w-full max-w-lg p-6 shadow-xl max-h-[90vh] overflow-y-auto">
        <h3 className="text-lg font-bold mb-4">New Order</h3>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label">Type</label>
            <select className="input" value={type} onChange={(e) => setType(e.target.value as 'PURCHASE' | 'SALE')}>
              <option value="SALE">SALE</option>
              <option value="PURCHASE">PURCHASE</option>
            </select>
          </div>
          <div>
            <label className="label">Customer / Reference</label>
            <input className="input" value={customer} onChange={(e) => setCustomer(e.target.value)} />
          </div>
          <div>
            <label className="label">Notes</label>
            <input className="input" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="label">Items</label>
              <button type="button" onClick={addLine} className="text-xs text-primary-400 hover:text-primary-300">+ Add line</button>
            </div>
            {lines.map((line, idx) => (
              <div key={idx} className="flex gap-2 items-center">
                <select className="input flex-1" value={line.item_id} onChange={(e) => {
                  const v = Number(e.target.value)
                  setLines(lines.map((l, i) => i === idx ? { ...l, item_id: v } : l))
                }}>
                  {items.map((it) => (
                    <option key={it.id} value={it.id}>{it.sku} — {it.name}</option>
                  ))}
                </select>
                <input type="number" min={1} className="input w-24" value={line.quantity} onChange={(e) => {
                  const v = Number(e.target.value)
                  setLines(lines.map((l, i) => i === idx ? { ...l, quantity: v } : l))
                }} />
                <button type="button" onClick={() => removeLine(idx)} className="text-slate-500 hover:text-red-400">×</button>
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">{saving ? 'Creating…' : 'Create'}</button>
          </div>
        </form>
      </div>
    </div>
  )
}

function OrderViewModal({ order, items, onClose }: { order: Order; items: Item[]; onClose: () => void }) {
  const itemMap = Object.fromEntries(items.map((i) => [i.id, i]))
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-slate-900 border border-slate-800 rounded-xl w-full max-w-md p-6 shadow-xl">
        <h3 className="text-lg font-bold mb-1">{order.order_number}</h3>
        <p className="text-sm text-slate-400 mb-4">{order.order_type} · <span className={`badge ${statusBadge[order.status]}`}>{order.status}</span></p>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between"><span className="text-slate-500">Customer</span><span className="text-slate-200">{order.customer_name || '—'}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">Total</span><span className="text-slate-200 font-medium">€{Number(order.total_amount).toFixed(2)}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">Created by</span><span className="text-slate-200">{order.created_by}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">Date</span><span className="text-slate-200">{new Date(order.created_at).toLocaleString()}</span></div>
          {order.notes && <div className="text-slate-400">{order.notes}</div>}
          <div className="pt-2 border-t border-slate-800">
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-2">Lines</p>
            {order.items.map((it) => {
              const item = itemMap[it.item_id]
              return (
                <div key={it.id} className="flex justify-between py-1">
                  <span className="text-slate-300">{item ? `${item.sku} — ${item.name}` : `Item #${it.item_id}`}</span>
                  <span className="text-slate-400">{it.quantity} × €{Number(it.unit_price).toFixed(2)}</span>
                </div>
              )
            })}
          </div>
        </div>
        <div className="flex justify-end mt-6">
          <button onClick={onClose} className="btn-secondary">Close</button>
        </div>
      </div>
    </div>
  )
}
