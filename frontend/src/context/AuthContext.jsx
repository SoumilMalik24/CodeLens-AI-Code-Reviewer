import { createContext, useContext, useState, useEffect } from 'react'
import { authAPI } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Try to restore session from the HTTP-only cookie via /auth/me.
    // This covers both the password login (cookie + localStorage token)
    // and the OAuth flow (cookie only, no localStorage token).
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
        // No valid cookie — user is logged out
        localStorage.clear()
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = (tokens) => {
    // Called after email/password login or signup.
    // Store the access token so the Bearer interceptor can use it.
    localStorage.setItem('access_token', tokens.access_token)
    if (tokens.refresh_token) {
      localStorage.setItem('refresh_token', tokens.refresh_token)
    }
    // Decode the token to get user info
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

  const loginFromOAuth = async () => {
    // Called after OAuth redirect — tokens are in HTTP-only cookies only.
    // We fetch user info from /auth/me instead.
    const res = await authAPI.me()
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
    return res.data
  }

  const logout = () => {
    localStorage.clear()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{
      user, loading,
      login, loginFromOAuth, logout,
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