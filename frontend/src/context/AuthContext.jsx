import { createContext, useContext, useState, useEffect } from 'react'
import { authAPI } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Try to restore session — check if we have a token in localStorage.
    const token = localStorage.getItem('access_token')
    if (!token) {
      setLoading(false)
      return
    }
    // Verify the token is still valid via /auth/me
    authAPI.me()
      .then(res => {
        setUser({
          id: res.data.id,
          role: res.data.role,
          email: res.data.email,
          full_name: res.data.full_name,
          github_connected: res.data.github_connected,
        })
        if (res.data.github_connected) {
          localStorage.setItem('github_connected', 'true')
        }
      })
      .catch(() => {
        // Token invalid or expired — clear everything
        localStorage.clear()
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = (tokens) => {
    // Store tokens in localStorage so the Bearer interceptor picks them up.
    localStorage.setItem('access_token', tokens.access_token)
    if (tokens.refresh_token) {
      localStorage.setItem('refresh_token', tokens.refresh_token)
    }
    // Decode the JWT to get user info immediately
    try {
      const payload = JSON.parse(atob(tokens.access_token.split('.')[1]))
      setUser({ id: payload.sub, role: tokens.role || payload.role })
    } catch {
      // Fallback: fetch from /auth/me
      authAPI.me().then(res => setUser({
        id: res.data.id,
        role: res.data.role,
        email: res.data.email,
        full_name: res.data.full_name,
        github_connected: res.data.github_connected,
      })).catch(() => {})
    }
  }

  const logout = () => {
    localStorage.clear()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{
      user, loading,
      login, logout,
      isLoggedIn: !!user,
      isAdmin: user?.role === 'admin',
      hasGithub: user?.github_connected || !!localStorage.getItem('github_connected')
    }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be inside AuthProvider')
  return ctx
}