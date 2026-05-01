import { useEffect, useState } from 'react'
import { Plus, Search, Pencil, Trash2, ScanBarcode, AlertTriangle } from 'lucide-react'
import { itemsApi, categoriesApi, suppliersApi } from '../api/warehouse'
import type { Item, Category, Supplier } from '../types'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'

export function Items() {
  const [items, setItems] = useState<Item[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [suppliers, setSuppliers] = useState<Supplier[]>([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [lowOnly, setLowOnly] = useState(false)
  const [modal, setModal] = useState<null | 'create' | 'edit' | 'scan'>(null)
  const [selected, setSelected] = useState<Item | null>(null)
  const { hasPermission } = useAuth()
  const { showToast } = useToast()

  const loadData = async () => {
    setLoading(true)
    try {
      const [it, cat, sup] = await Promise.all([
        itemsApi.list({ limit: 200, low_stock: lowOnly }),
        categoriesApi.list({ limit: 200 }),
        suppliersApi.list({ limit: 200 }),
      ])
      setItems(it)
      setCategories(cat)
      setSuppliers(sup)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [lowOnly])

  const filtered = items.filter(
    (i) =>
      i.name.toLowerCase().includes(q.toLowerCase()) ||
      i.sku.toLowerCase().includes(q.toLowerCase())
  )

  const catMap = Object.fromEntries(categories.map((c) => [c.id, c.name]))
  const supMap = Object.fromEntries(suppliers.map((s) => [s.id, s.name]))

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">Items</h2>
          <p className="text-sm text-slate-400">Manage SKUs, stock levels and barcodes.</p>
        </div>
        {hasPermission('items:write') && (
          <button onClick={() => { setSelected(null); setModal('create') }} className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Item
          </button>
        )}
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by name or SKU…"
            className="input pl-9"
          />
        </div>
        <label className="inline-flex items-center gap-2 text-sm text-slate-400 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={lowOnly}
            onChange={(e) => setLowOnly(e.target.checked)}
            className="rounded border-slate-700 bg-slate-900 text-primary-600 focus:ring-primary-500"
          />
          Low stock only
        </label>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-500 uppercase bg-slate-900/50 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">SKU</th>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Supplier</th>
              <th className="px-4 py-3">Stock</th>
              <th className="px-4 py-3">Price</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {loading ? (
              <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-500">Loading…</td></tr>
            ) : filtered.length === 0 ? (
              <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-500">No items found.</td></tr>
            ) : (
              filtered.map((i) => (
                <tr key={i.id} className="hover:bg-slate-900/40 transition-colors">
                  <td className="px-4 py-3 font-mono text-slate-300">{i.sku}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      {i.is_low_stock && <AlertTriangle className="w-4 h-4 text-amber-400" />}
                      <span className="font-medium text-slate-200">{i.name}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-400">{catMap[i.category_id || 0] || '—'}</td>
                  <td className="px-4 py-3 text-slate-400">{supMap[i.supplier_id || 0] || '—'}</td>
                  <td className="px-4 py-3">
                    <span className={`font-medium ${i.is_low_stock ? 'text-amber-400' : 'text-slate-200'}`}>
                      {i.quantity_on_hand}
                    </span>
                    <span className="text-xs text-slate-500"> / {i.reorder_point}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-200">€{Number(i.unit_price).toFixed(2)}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      {hasPermission('items:write') && (
                        <>
                          <button
                            onClick={() => { setSelected(i); setModal('scan') }}
                            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400"
                            title="Barcode scan"
                          >
                            <ScanBarcode className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => { setSelected(i); setModal('edit') }}
                            className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400"
                            title="Edit"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                        </>
                      )}
                      {hasPermission('items:delete') && (
                        <button
                          onClick={async () => {
                            if (!confirm('Delete this item?')) return
                            try {
                              await itemsApi.remove(i.id)
                              showToast('Item deleted', 'success')
                              loadData()
                            } catch (err) {
                              showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
                            }
                          }}
                          className="p-1.5 rounded-md hover:bg-red-900/30 text-red-400"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4" />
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

      {modal === 'create' && <ItemModal onClose={() => setModal(null)} onSave={loadData} categories={categories} suppliers={suppliers} showToast={showToast} />}
      {modal === 'edit' && selected && (
        <ItemModal onClose={() => setModal(null)} onSave={loadData} categories={categories} suppliers={suppliers} item={selected} showToast={showToast} />
      )}
      {modal === 'scan' && selected && <ScanModal item={selected} onClose={() => setModal(null)} onSave={loadData} showToast={showToast} />}
    </div>
  )
}

function ItemModal({
  onClose,
  onSave,
  categories,
  suppliers,
  item,
  showToast,
}: {
  onClose: () => void
  onSave: () => void
  categories: Category[]
  suppliers: Supplier[]
  item?: Item
  showToast: (msg: string, type?: 'success' | 'error' | 'info') => void
}) {
  const [form, setForm] = useState<Partial<Item>>({
    sku: item?.sku || '',
    name: item?.name || '',
    description: item?.description || '',
    barcode: item?.barcode || '',
    unit_price: item?.unit_price || '0.00',
    quantity_on_hand: item?.quantity_on_hand ?? 0,
    reorder_point: item?.reorder_point ?? 10,
    category_id: item?.category_id,
    supplier_id: item?.supplier_id,
  })
  const [saving, setSaving] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      if (item) {
        await itemsApi.update(item.id, form)
        showToast('Item updated', 'success')
      } else {
        await itemsApi.create(form)
        showToast('Item created', 'success')
      }
      onSave()
      onClose()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Save failed', 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-slate-900 border border-slate-800 rounded-xl w-full max-w-lg p-6 shadow-xl">
        <h3 className="text-lg font-bold mb-4">{item ? 'Edit Item' : 'New Item'}</h3>
        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">SKU</label>
              <input className="input" value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value })} required />
            </div>
            <div>
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
          </div>
          <div>
            <label className="label">Description</label>
            <input className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Barcode</label>
              <input className="input" value={form.barcode} onChange={(e) => setForm({ ...form, barcode: e.target.value })} />
            </div>
            <div>
              <label className="label">Unit Price</label>
              <input className="input" type="number" step="0.01" value={form.unit_price} onChange={(e) => setForm({ ...form, unit_price: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Quantity</label>
              <input className="input" type="number" value={form.quantity_on_hand} onChange={(e) => setForm({ ...form, quantity_on_hand: Number(e.target.value) })} />
            </div>
            <div>
              <label className="label">Reorder Point</label>
              <input className="input" type="number" value={form.reorder_point} onChange={(e) => setForm({ ...form, reorder_point: Number(e.target.value) })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Category</label>
              <select className="input" value={form.category_id ?? ''} onChange={(e) => setForm({ ...form, category_id: e.target.value ? Number(e.target.value) : undefined })}>
                <option value="">—</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Supplier</label>
              <select className="input" value={form.supplier_id ?? ''} onChange={(e) => setForm({ ...form, supplier_id: e.target.value ? Number(e.target.value) : undefined })}>
                <option value="">—</option>
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">{saving ? 'Saving…' : 'Save'}</button>
          </div>
        </form>
      </div>
    </div>
  )
}

function ScanModal({ item, onClose, onSave, showToast }: { item: Item; onClose: () => void; onSave: () => void; showToast: (msg: string, type?: 'success' | 'error' | 'info') => void }) {
  const [qty, setQty] = useState(1)
  const [type, setType] = useState('INBOUND')
  const [notes, setNotes] = useState('')
  const [saving, setSaving] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await itemsApi.barcodeScan(item.id, { quantity: qty, movement_type: type, notes })
      showToast(`Barcode scan ${type} recorded`, 'success')
      onSave()
      onClose()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Scan failed', 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-slate-900 border border-slate-800 rounded-xl w-full max-w-sm p-6 shadow-xl">
        <h3 className="text-lg font-bold mb-1">Barcode Scan</h3>
        <p className="text-sm text-slate-400 mb-4">{item.sku} — {item.name}</p>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label">Movement Type</label>
            <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
              <option>INBOUND</option>
              <option>OUTBOUND</option>
              <option>ADJUSTMENT</option>
              <option>RETURN</option>
            </select>
          </div>
          <div>
            <label className="label">Quantity</label>
            <input className="input" type="number" min={1} value={qty} onChange={(e) => setQty(Number(e.target.value))} />
          </div>
          <div>
            <label className="label">Notes</label>
            <input className="input" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">{saving ? 'Saving…' : 'Confirm'}</button>
          </div>
        </form>
      </div>
    </div>
  )
}
