import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { UserInfo } from '../types'
import { authApi } from '../api/auth'

interface AuthContextValue {
  user: UserInfo | null
  token: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  loading: boolean
  hasPermission: (perm: string) => boolean
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null)
  const [token, setToken] = useState<string | null>(localStorage.getItem('sw_token'))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (token) {
      authApi
        .me()
        .then((u) => setUser(u))
        .catch(() => {
          localStorage.removeItem('sw_token')
          setToken(null)
        })
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [token])

  const login = async (email: string, password: string) => {
    const res = await authApi.login(email, password)
    localStorage.setItem('sw_token', res.access_token)
    setToken(res.access_token)
    const u = await authApi.me()
    setUser(u)
  }

  const logout = () => {
    localStorage.removeItem('sw_token')
    setToken(null)
    setUser(null)
  }

  const hasPermission = (perm: string) => {
    if (!user) return false
    return user.permissions.includes(perm)
  }

  return (
    <AuthContext.Provider value={{ user, token, login, logout, loading, hasPermission }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
