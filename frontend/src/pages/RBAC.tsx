import { useEffect, useState } from 'react'
import { ShieldCheck, UserCheck, UserX } from 'lucide-react'
import { rbacApi } from '../api/analytics'
import type { Role, Permission } from '../types'
import { useToast } from '../contexts/ToastContext'

export function RBAC() {
  const [roles, setRoles] = useState<Role[]>([])
  const [perms, setPerms] = useState<Permission[]>([])
  const [loading, setLoading] = useState(true)
  const [email, setEmail] = useState('')
  const [roleName, setRoleName] = useState('')
  const [message, setMessage] = useState('')
  const { showToast } = useToast()

  useEffect(() => {
    if (!message) return
    const t = setTimeout(() => setMessage(''), 4000)
    return () => clearTimeout(t)
  }, [message])

  const loadData = async () => {
    setLoading(true)
    try {
      const [r, p] = await Promise.all([rbacApi.listRoles(), rbacApi.listPermissions()])
      setRoles(r)
      setPerms(p)
    } catch (err) {
      console.error('RBAC load failed:', err)
      showToast('Failed to load RBAC data', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const assign = async () => {
    if (!email || !roleName) return
    try {
      await rbacApi.assignRole(email, roleName)
      setMessage(`Assigned ${roleName} to ${email}`)
      showToast(`Assigned ${roleName} to ${email}`, 'success')
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Error assigning role'
      setMessage(msg)
      showToast(msg, 'error')
    }
  }

  const remove = async () => {
    if (!email || !roleName) return
    try {
      await rbacApi.removeRole(email, roleName)
      setMessage(`Removed ${roleName} from ${email}`)
      showToast(`Removed ${roleName} from ${email}`, 'success')
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Error removing role'
      setMessage(msg)
      showToast(msg, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold">RBAC Administration</h2>
        <p className="text-sm text-slate-400">Roles, permissions and user assignments.</p>
      </div>

      {message && (
        <div className="text-sm text-primary-300 bg-primary-900/20 border border-primary-900/40 rounded-lg px-3 py-2">
          {message}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-4">
            <ShieldCheck className="w-5 h-5 text-primary-400" />
            <h3 className="font-semibold">Roles</h3>
          </div>
          {loading ? (
            <div className="text-sm text-slate-500">Loading…</div>
          ) : (
            <div className="space-y-2">
              {roles.map((r) => (
                <div key={r.id} className="flex items-center justify-between px-3 py-2 bg-slate-900/50 rounded-lg border border-slate-800">
                  <div>
                    <div className="text-sm font-medium text-slate-200">{r.name}</div>
                    <div className="text-xs text-slate-500">{r.description || 'No description'}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5">
          <div className="flex items-center gap-2 mb-4">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <h3 className="font-semibold">Permissions</h3>
          </div>
          {loading ? (
            <div className="text-sm text-slate-500">Loading…</div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {perms.map((p) => (
                <span key={p.id} className="px-2 py-1 rounded-md bg-slate-800 text-xs text-slate-300 border border-slate-700">
                  {p.name}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card p-5">
        <h3 className="font-semibold mb-4">Assign / Remove Role</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="label">User Email</label>
            <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="user@example.com" />
          </div>
          <div>
            <label className="label">Role</label>
            <select className="input" value={roleName} onChange={(e) => setRoleName(e.target.value)}>
              <option value="">Select role</option>
              {roles.map((r) => (
                <option key={r.id} value={r.name}>{r.name}</option>
              ))}
            </select>
          </div>
          <div className="flex gap-3">
            <button onClick={assign} className="btn-primary flex-1">
              <UserCheck className="w-4 h-4" />
              Assign
            </button>
            <button onClick={remove} className="btn-danger flex-1">
              <UserX className="w-4 h-4" />
              Remove
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
