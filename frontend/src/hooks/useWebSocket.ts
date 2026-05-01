import { useEffect, useRef, useState, useCallback } from 'react'
import type { AlertEvent } from '../types'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/alerts'

interface AlertMessage extends AlertEvent {
  _id: number
}

export function useWebSocket() {
  const [alerts, setAlerts] = useState<AlertMessage[]>([])
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const idCounter = useRef(0)

  const clearReconnect = useCallback(() => {
    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current)
      reconnectTimer.current = null
    }
  }, [])

  const connect = useCallback(() => {
    clearReconnect()
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => setConnected(true)

    ws.onclose = () => {
      setConnected(false)
      wsRef.current = null
      reconnectTimer.current = setTimeout(() => connect(), 5000)
    }

    ws.onerror = () => {
      setConnected(false)
    }

    ws.onmessage = (ev) => {
      try {
        const data: AlertEvent = JSON.parse(ev.data)
        idCounter.current += 1
        setAlerts((prev) => [{ ...data, _id: idCounter.current }, ...prev].slice(0, 50))
      } catch {
        /* ignore malformed messages */
      }
    }
  }, [clearReconnect])

  const disconnect = useCallback(() => {
    clearReconnect()
    wsRef.current?.close()
    wsRef.current = null
    setConnected(false)
  }, [clearReconnect])

  useEffect(() => {
    connect()
    return () => disconnect()
  }, [connect, disconnect])

  return { alerts, connected, connect, disconnect }
}
