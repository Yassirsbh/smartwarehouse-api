import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { inventoryApi } from '../api/analytics'
import type { LegacyItem } from '../types'
import { useToast } from '../contexts/ToastContext'

export function Inventory() {
  const [list, setList] = useState<LegacyItem[]>([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const { showToast } = useToast()

  useEffect(() => {
    setLoading(true)
    inventoryApi
      .listLegacy({ limit: 200 })
      .then((d) => setList(d))
      .catch((err) => {
        console.error('Legacy inventory load failed:', err)
        showToast('Failed to load legacy inventory', 'error')
      })
      .finally(() => setLoading(false))
  }, [])

  const filtered = list.filter(
    (i) =>
      i.product_name.toLowerCase().includes(q.toLowerCase()) ||
      i.legacy_sku.toLowerCase().includes(q.toLowerCase())
  )

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-bold">Legacy Inventory</h2>
        <p className="text-sm text-slate-400">Read-only view of the legacy MariaDB inventory.</p>
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search legacy SKU or product name…"
          className="input pl-9"
        />
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-500 uppercase bg-slate-900/50 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Legacy SKU</th>
              <th className="px-4 py-3">Product</th>
              <th className="px-4 py-3">Qty</th>
              <th className="px-4 py-3">Location</th>
              <th className="px-4 py-3">Last Updated</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-500">Loading…</td></tr>
            ) : filtered.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-500">No legacy items.</td></tr>
            ) : (
              filtered.map((i) => (
                <tr key={i.id} className="hover:bg-slate-900/40 transition-colors">
                  <td className="px-4 py-3 font-mono text-slate-300">{i.legacy_sku}</td>
                  <td className="px-4 py-3 font-medium text-slate-200">{i.product_name}</td>
                  <td className="px-4 py-3 text-slate-200">{i.quantity}</td>
                  <td className="px-4 py-3 text-slate-400">{i.warehouse_location || '—'}</td>
                  <td className="px-4 py-3 text-slate-500">{i.last_updated || '—'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
