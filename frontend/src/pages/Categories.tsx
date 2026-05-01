import { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import { categoriesApi } from '../api/warehouse'
import type { Category } from '../types'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'

export function Categories() {
  const [list, setList] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState<null | 'create' | 'edit'>(null)
  const [selected, setSelected] = useState<Category | null>(null)
  const { hasPermission } = useAuth()
  const { showToast } = useToast()

  const loadData = async () => {
    setLoading(true)
    try {
      const data = await categoriesApi.list({ limit: 200 })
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
          <h2 className="text-xl font-bold">Categories</h2>
          <p className="text-sm text-slate-400">Organize items by category.</p>
        </div>
        {hasPermission('items:write') && (
          <button onClick={() => { setSelected(null); setModal('create') }} className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Category
          </button>
        )}
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-500 uppercase bg-slate-900/50 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Description</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {loading ? (
              <tr><td colSpan={3} className="px-4 py-8 text-center text-slate-500">Loading…</td></tr>
            ) : list.length === 0 ? (
              <tr><td colSpan={3} className="px-4 py-8 text-center text-slate-500">No categories.</td></tr>
            ) : (
              list.map((c) => (
                <tr key={c.id} className="hover:bg-slate-900/40 transition-colors">
                  <td className="px-4 py-3 font-medium text-slate-200">{c.name}</td>
                  <td className="px-4 py-3 text-slate-400">{c.description || '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      {hasPermission('items:write') && (
                        <button onClick={() => { setSelected(c); setModal('edit') }} className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400">
                          <Pencil className="w-4 h-4" />
                        </button>
                      )}
                      {hasPermission('items:delete') && (
                        <button
                          onClick={async () => {
                            if (!confirm('Delete this category?')) return
                            try {
                              await categoriesApi.remove(c.id)
                              showToast('Category deleted', 'success')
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

      {modal === 'create' && <CatModal onClose={() => setModal(null)} onSave={loadData} showToast={showToast} />}
      {modal === 'edit' && selected && <CatModal onClose={() => setModal(null)} onSave={loadData} category={selected} showToast={showToast} />}
    </div>
  )
}

function CatModal({ onClose, onSave, category, showToast }: { onClose: () => void; onSave: () => void; category?: Category; showToast: (msg: string, type?: 'success' | 'error' | 'info') => void }) {
  const [name, setName] = useState(category?.name || '')
  const [desc, setDesc] = useState(category?.description || '')
  const [saving, setSaving] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      if (category) {
        await categoriesApi.update(category.id, { name, description: desc })
        showToast('Category updated', 'success')
      } else {
        await categoriesApi.create({ name, description: desc })
        showToast('Category created', 'success')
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
        <h3 className="text-lg font-bold mb-4">{category ? 'Edit Category' : 'New Category'}</h3>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label">Name</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div>
            <label className="label">Description</label>
            <input className="input" value={desc} onChange={(e) => setDesc(e.target.value)} />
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
