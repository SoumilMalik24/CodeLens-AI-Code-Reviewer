import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  headers: { 'Content-Type': 'application/json' },
  withCredentials: true,  // send HTTP-only cookies on every request
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auth-route URLs that should never trigger a refresh/redirect loop
const AUTH_ROUTES = ['/auth/me', '/auth/refresh', '/auth/login', '/auth/signup']

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const url = original?.url || ''

    // Skip retry logic for auth endpoints — let the caller handle 401 directly.
    // Without this guard, /auth/me 401 → redirect to /login → page reload
    // → /auth/me 401 → redirect … infinite loop.
    const isAuthRoute = AUTH_ROUTES.some(r => url.includes(r))
    if (isAuthRoute) return Promise.reject(error)

    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      try {
        const refresh = localStorage.getItem('refresh_token')
        if (!refresh) throw new Error('no refresh token')
        const res = await axios.post('/api/auth/refresh', { refresh_token: refresh })
        localStorage.setItem('access_token', res.data.access_token)
        original.headers.Authorization = `Bearer ${res.data.access_token}`
        return api(original)
      } catch {
        localStorage.clear()
        // Only redirect if we're not already on an auth page
        if (!window.location.pathname.startsWith('/login') &&
            !window.location.pathname.startsWith('/signup')) {
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  signup: (d) => api.post('/auth/signup', d),
  login: (d) => api.post('/auth/login', d),
  refresh: (d) => api.post('/auth/refresh', d),
  me: () => api.get('/auth/me'),
  getGoogleUrl: () => api.get('/auth/google'),
  getGithubUrl: () => api.get('/auth/github'),
}

export const reviewAPI = {
  submitCode: (d) => api.post('/review/code', d),
  submitRepo: (d) => api.post('/review/repo', d),
  getStatus: (id) => api.get(`/review/status/${id}`),
  submitFeedback: (d) => api.post('/review/feedback', d),
}

export const historyAPI = {
  getHistory: () => api.get('/history/'),
  getDetail: (id) => api.get(`/history/${id}`),
}

export const adminAPI = {
  getStats: () => api.get('/admin/stats'),
  getUsers: () => api.get('/admin/users'),
  getReviews: () => api.get('/admin/reviews'),
  updateRole: (id, role) => api.patch(`/admin/users/${id}/role`, { role }),
}

export default api