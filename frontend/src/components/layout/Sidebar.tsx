import { Link, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Package,
  Tag,
  Truck,
  ClipboardList,
  Archive,
  Shield,
  LogOut,
  Radio,
  AlertTriangle,
} from 'lucide-react'
import { useAuth } from '../../contexts/AuthContext'
import { useWebSocket } from '../../hooks/useWebSocket'

const nav = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard', perm: 'analytics:read' },
  { to: '/items', icon: Package, label: 'Items', perm: 'items:read' },
  { to: '/categories', icon: Tag, label: 'Categories', perm: 'items:read' },
  { to: '/suppliers', icon: Truck, label: 'Suppliers', perm: 'suppliers:read' },
  { to: '/orders', icon: ClipboardList, label: 'Orders', perm: 'orders:read' },
  { to: '/inventory', icon: Archive, label: 'Legacy Inventory', perm: 'items:read' },
  { to: '/rbac', icon: Shield, label: 'RBAC', perm: 'rbac:admin' },
]

export function Sidebar() {
  const { pathname } = useLocation()
  const { user, logout, hasPermission } = useAuth()
  const { connected, alerts } = useWebSocket()

  const alertCount = alerts.length
  const stockAlerts = alerts.filter((a) => a.event === 'stock_alert').length

  return (
    <aside className="hidden md:flex flex-col w-64 h-screen sticky top-0 bg-slate-900 border-r border-slate-800">
      <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-800">
        <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center">
          <Package className="w-5 h-5 text-white" />
        </div>
        <span className="font-bold text-lg tracking-tight">SmartWarehouse</span>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {nav.map((item) => {
          if (!hasPermission(item.perm)) return null
          const active = pathname === item.to
          return (
            <Link
              key={item.to}
              to={item.to}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? 'bg-primary-600/10 text-primary-400'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
              }`}
            >
              <item.icon className="w-4 h-4" />
              {item.label}
            </Link>
          )
        })}
      </nav>

      <div className="px-4 py-4 border-t border-slate-800 space-y-3">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <Radio className={`w-3 h-3 ${connected ? 'text-emerald-400' : 'text-red-400'}`} />
          <span>{connected ? 'Live alerts' : 'WS offline'}</span>
          {alertCount > 0 && (
            <span className="ml-auto flex items-center gap-1 text-amber-400">
              <AlertTriangle className="w-3 h-3" />
              {stockAlerts > 0 ? `${stockAlerts} stock` : `${alertCount}`}
            </span>
          )}
        </div>
        <div className="text-xs text-slate-400 truncate">{user?.email}</div>
        <button onClick={logout} className="btn-secondary w-full text-xs">
          <LogOut className="w-4 h-4" />
          Logout
        </button>
      </div>
    </aside>
  )
}
