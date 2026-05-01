import { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import { suppliersApi } from '../api/warehouse'
import type { Supplier } from '../types'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'

export function Suppliers() {
  const [list, setList] = useState<Supplier[]>([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState<null | 'create' | 'edit'>(null)
  const [selected, setSelected] = useState<Supplier | null>(null)
  const { hasPermission } = useAuth()
  const { showToast } = useToast()

  const loadData = async () => {
    setLoading(true)
    try {
      const data = await suppliersApi.list({ limit: 200 })
      setList(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold">Suppliers</h2>
          <p className="text-sm text-slate-400">Manage supplier contacts.</p>
        </div>
        {hasPermission('suppliers:write') && (
          <button onClick={() => { setSelected(null); setModal('create') }} className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Supplier
          </button>
        )}
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-500 uppercase bg-slate-900/50 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Phone</th>
              <th className="px-4 py-3">Address</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-500">Loading…</td></tr>
            ) : list.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-500">No suppliers.</td></tr>
            ) : (
              list.map((s) => (
                <tr key={s.id} className="hover:bg-slate-900/40 transition-colors">
                  <td className="px-4 py-3 font-medium text-slate-200">{s.name}</td>
                  <td className="px-4 py-3 text-slate-400">{s.contact_email || '—'}</td>
                  <td className="px-4 py-3 text-slate-400">{s.contact_phone || '—'}</td>
                  <td className="px-4 py-3 text-slate-400">{s.address || '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      {hasPermission('suppliers:write') && (
                        <button onClick={() => { setSelected(s); setModal('edit') }} className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400">
                          <Pencil className="w-4 h-4" />
                        </button>
                      )}
                      {hasPermission('suppliers:write') && (
                        <button
                          onClick={async () => {
                            if (!confirm('Delete this supplier?')) return
                            try {
                              await suppliersApi.remove(s.id)
                              showToast('Supplier deleted', 'success')
                              loadData()
                            } catch (err) {
                              showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
                            }
                          }}
                          className="p-1.5 rounded-md hover:bg-red-900/30 text-red-400"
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

      {modal === 'create' && <SupModal onClose={() => setModal(null)} onSave={loadData} showToast={showToast} />}
      {modal === 'edit' && selected && <SupModal onClose={() => setModal(null)} onSave={loadData} supplier={selected} showToast={showToast} />}
    </div>
  )
}

function SupModal({ onClose, onSave, supplier, showToast }: { onClose: () => void; onSave: () => void; supplier?: Supplier; showToast: (msg: string, type?: 'success' | 'error' | 'info') => void }) {
  const [form, setForm] = useState({
    name: supplier?.name || '',
    contact_email: supplier?.contact_email || '',
    contact_phone: supplier?.contact_phone || '',
    address: supplier?.address || '',
  })
  const [saving, setSaving] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      if (supplier) {
        await suppliersApi.update(supplier.id, form)
        showToast('Supplier updated', 'success')
      } else {
        await suppliersApi.create(form)
        showToast('Supplier created', 'success')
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
      <div className="relative bg-slate-900 border border-slate-800 rounded-xl w-full max-w-md p-6 shadow-xl">
        <h3 className="text-lg font-bold mb-4">{supplier ? 'Edit Supplier' : 'New Supplier'}</h3>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label">Name</label>
            <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          </div>
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} />
          </div>
          <div>
            <label className="label">Phone</label>
            <input className="input" value={form.contact_phone} onChange={(e) => setForm({ ...form, contact_phone: e.target.value })} />
          </div>
          <div>
            <label className="label">Address</label>
            <input className="input" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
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
