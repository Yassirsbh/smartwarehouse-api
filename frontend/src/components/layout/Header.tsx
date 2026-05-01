import { Bell, Menu, Radio } from 'lucide-react'
import { useState } from 'react'
import { useWebSocket } from '../../hooks/useWebSocket'

export function Header({ onMenu }: { onMenu: () => void }) {
  const { alerts, connected } = useWebSocket()
  const [open, setOpen] = useState(false)

  return (
    <header className="sticky top-0 z-30 bg-slate-950/80 backdrop-blur border-b border-slate-800 px-4 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <button onClick={onMenu} className="md:hidden p-2 rounded-lg hover:bg-slate-800 text-slate-400 transition-colors">
          <Menu className="w-5 h-5" />
        </button>
        <h1 className="text-sm font-semibold text-slate-200">SmartWarehouse</h1>
      </div>

      <div className="flex items-center gap-3">
        <div className={`hidden sm:flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium border transition-all ${
          connected
            ? 'bg-emerald-950/50 border-emerald-800 text-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.15)]'
            : 'bg-red-950/50 border-red-800 text-red-400'
        }`}>
          <Radio className={`w-3 h-3 ${connected ? 'animate-pulse' : ''}`} />
          {connected ? 'Live' : 'Offline'}
        </div>

        <div className="relative">
          <button
            onClick={() => setOpen((v) => !v)}
            className="relative p-2 rounded-lg hover:bg-slate-800 text-slate-400 transition-colors"
          >
            <Bell className="w-5 h-5" />
            {alerts.length > 0 && (
              <span className="absolute top-1 right-1 w-2.5 h-2.5 bg-primary-500 rounded-full ring-2 ring-slate-950 animate-pulse" />
            )}
          </button>

          {open && (
            <div className="absolute right-0 mt-2 w-80 bg-slate-900 border border-slate-800 rounded-xl shadow-xl overflow-hidden animate-fade-in">
              <div className="px-4 py-3 border-b border-slate-800 text-xs font-medium text-slate-400 uppercase tracking-wider flex items-center justify-between">
                <span>Real-time Alerts</span>
                <span className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-400' : 'bg-red-400'}`} />
              </div>
              <div className="max-h-64 overflow-y-auto">
                {alerts.length === 0 ? (
                  <div className="px-4 py-6 text-sm text-slate-500 text-center">No alerts yet</div>
                ) : (
                  alerts.slice(0, 20).map((a) => (
                    <div key={a._id} className="px-4 py-3 border-b border-slate-800/50 text-sm hover:bg-slate-800/30 transition-colors">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-slate-200 capitalize">{a.event.replace('_', ' ')}</span>
                        <span className="text-xs text-slate-500">{a.sku || a.order_id}</span>
                      </div>
                      <div className="text-xs text-slate-400 mt-0.5">
                        {a.quantity && `${a.quantity} pcs`} {a.type && `· ${a.type}`} {a.by && `by ${a.by}`}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
