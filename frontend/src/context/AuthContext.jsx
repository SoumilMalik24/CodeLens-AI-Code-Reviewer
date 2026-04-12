import { createContext, useContext, useState, useEffect, useRef } from 'react'
import { authAPI } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const didLogin = useRef(false)  // tracks if login() was called this session

  useEffect(() => {
    // If login() was already called (e.g. from AuthCallback or Signup),
    // the user is already set — skip the /auth/me verification.
    if (didLogin.current) {
      setLoading(false)
      return
    }

    // Try to restore session from localStorage
    const token = localStorage.getItem('access_token')
    if (!token) {
      setLoading(false)
      return
    }

    // Verify the stored token is still valid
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

    // Mark that login was called — prevents useEffect from overwriting state
    didLogin.current = true

    // Decode the JWT to get user info immediately (synchronous, no network)
    try {
      const payload = JSON.parse(atob(tokens.access_token.split('.')[1]))
      setUser({
        id: payload.sub,
        role: tokens.role || payload.role,
        github_connected: tokens.github_connected === 'true' || false,
      })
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

    // Set loading to false immediately so ProtectedRoute doesn't block
    setLoading(false)
  }

  const logout = () => {
    localStorage.clear()
    didLogin.current = false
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