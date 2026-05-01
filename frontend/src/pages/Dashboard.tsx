import { useEffect, useState } from 'react'
import {
  Package,
  Truck,
  Tag,
  ClipboardList,
  TrendingUp,
  AlertTriangle,
  DollarSign,
} from 'lucide-react'
import { analyticsApi } from '../api/analytics'
import type { DashboardStats, StockLevelsResponse } from '../types'
import { useToast } from '../contexts/ToastContext'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts'

export function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [stock, setStock] = useState<StockLevelsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const { showToast } = useToast()

  useEffect(() => {
    setLoading(true)
    Promise.all([analyticsApi.dashboard(), analyticsApi.stockLevels(true)])
      .then(([s, st]) => {
        setStats(s)
        setStock(st)
      })
      .catch((err) => {
        console.error('Dashboard load failed:', err)
        showToast('Failed to load dashboard data', 'error')
      })
      .finally(() => setLoading(false))
  }, [])

  const orderData = stats
    ? [
        { name: 'Pending', value: stats.orders_pending },
        { name: 'Confirmed', value: stats.orders_confirmed },
        { name: 'Processing', value: stats.orders_processing },
        { name: 'Shipped', value: stats.orders_shipped },
        { name: 'Delivered', value: stats.orders_delivered },
        { name: 'Cancelled', value: stats.orders_cancelled },
      ]
    : []

  const stockData = stock?.items.slice(0, 10).map((i) => ({
    name: i.sku,
    qty: i.quantity_on_hand,
    reorder: i.reorder_point,
  })) || []

  const COLORS = ['#3b82f6', '#60a5fa', '#93c5fd', '#2563eb', '#1d4ed8', '#ef4444']

  if (loading) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="card h-28" />
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold">Dashboard</h2>
        <p className="text-sm text-slate-400">Real-time overview of your warehouse.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Package} label="Total Items" value={stats?.total_items ?? 0} />
        <StatCard icon={Truck} label="Suppliers" value={stats?.total_suppliers ?? 0} />
        <StatCard icon={Tag} label="Categories" value={stats?.total_categories ?? 0} />
        <StatCard icon={ClipboardList} label="Orders" value={stats?.total_orders ?? 0} />
        <StatCard
          icon={AlertTriangle}
          label="Low Stock"
          value={stats?.low_stock_items ?? 0}
          accent="text-amber-400"
        />
        <StatCard
          icon={DollarSign}
          label="Stock Value"
          value={`€${Number(stats?.total_stock_value ?? 0).toLocaleString()}`}
        />
        <StatCard icon={TrendingUp} label="Active Items" value={stats?.total_active_items ?? 0} />
        <StatCard icon={ClipboardList} label="Pending Orders" value={stats?.orders_pending ?? 0} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-200 mb-4">Orders by Status</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={orderData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80}>
                  {orderData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Legend
                  verticalAlign="bottom"
                  height={36}
                  formatter={(value: string) => <span className="text-slate-400 text-xs">{value}</span>}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '0.5rem',
                    color: '#e2e8f0',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-200 mb-4">Low Stock Items (Top 10)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stockData}>
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '0.5rem',
                    color: '#e2e8f0',
                  }}
                />
                <Bar dataKey="qty" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="reorder" fill="#ef4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({
  icon: Icon,
  label,
  value,
  accent,
}: {
  icon: React.ElementType
  label: string
  value: string | number
  accent?: string
}) {
  return (
    <div className="card p-5 flex items-start justify-between">
      <div>
        <p className="text-xs text-slate-500 uppercase tracking-wider font-medium">{label}</p>
        <p className={`text-2xl font-bold mt-1 ${accent || 'text-slate-100'}`}>{value}</p>
      </div>
      <div className="p-2 bg-slate-800 rounded-lg text-slate-400">
        <Icon className="w-5 h-5" />
      </div>
    </div>
  )
}
