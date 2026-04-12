import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { authAPI } from '../api/client'
import { Code2, GitBranch } from 'lucide-react'

export default function Login() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await authAPI.login(form)
      login(res.data)
      navigate('/home')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  const handleGithub = async () => {
    try {
      const res = await authAPI.getGithubUrl()
      window.location.href = res.data.url
    } catch {
      setError('GitHub login failed')
    }
  }

  const handleGoogle = async () => {
    try {
      const res = await authAPI.getGoogleUrl()
      window.location.href = res.data.url
    } catch {
      setError('Google login failed')
    }
  }

  return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 bg-[#00DC82] rounded-xl mb-4">
            <Code2 size={22} className="text-[#0D1117]" />
          </div>
          <h1 className="text-2xl font-bold text-[#E6EDF3] mb-1">Welcome back</h1>
          <p className="text-[#8B949E] text-sm">Sign in to your account</p>
        </div>

        <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-6">
          {/* GitHub login — primary CTA */}
          <button
            onClick={handleGithub}
            className="w-full flex items-center justify-center gap-2 bg-[#E6EDF3] hover:bg-white text-[#0D1117] font-semibold py-2.5 rounded-lg transition-all mb-3"
          >
            <GitBranch size={18} />
            Continue with GitHub
          </button>

          {/* Google login */}
          <button
            onClick={handleGoogle}
            className="w-full flex items-center justify-center gap-2 bg-[#21262D] hover:bg-[#30363D] border border-[#30363D] text-[#E6EDF3] font-medium py-2.5 rounded-lg transition-all mb-4"
          >
            <svg width="16" height="16" viewBox="0 0 18 18">
              <path fill="#4285F4" d="M16.51 8H8.98v3h4.3c-.18 1-.74 1.48-1.6 2.04v2.01h2.6a7.8 7.8 0 0 0 2.38-5.88c0-.57-.05-.66-.15-1.18z"/>
              <path fill="#34A853" d="M8.98 17c2.16 0 3.97-.72 5.3-1.94l-2.6-2.04a4.8 4.8 0 0 1-7.18-2.54H1.83v2.07A8 8 0 0 0 8.98 17z"/>
              <path fill="#FBBC05" d="M4.5 10.52a4.8 4.8 0 0 1 0-3.04V5.41H1.83a8 8 0 0 0 0 7.18l2.67-2.07z"/>
              <path fill="#EA4335" d="M8.98 4.18c1.17 0 2.23.4 3.06 1.2l2.3-2.3A8 8 0 0 0 1.83 5.4L4.5 7.49a4.77 4.77 0 0 1 4.48-3.3z"/>
            </svg>
            Continue with Google
          </button>

          <div className="flex items-center gap-3 mb-4">
            <div className="flex-1 h-px bg-[#30363D]"/>
            <span className="text-xs text-[#8B949E]">or email</span>
            <div className="flex-1 h-px bg-[#30363D]"/>
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/20 text-red-400 text-sm px-3 py-2 rounded-lg mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            {[
              { name: 'email', type: 'email', placeholder: 'Email' },
              { name: 'password', type: 'password', placeholder: 'Password' },
            ].map(f => (
              <input
                key={f.name}
                type={f.type}
                placeholder={f.placeholder}
                value={form[f.name]}
                onChange={e => setForm({ ...form, [e.target.name]: e.target.value })}
                name={f.name}
                required
                className="w-full bg-[#0D1117] border border-[#30363D] text-[#E6EDF3] placeholder-[#8B949E] px-3 py-2.5 rounded-lg focus:outline-none focus:border-[#00DC82] transition-all text-sm"
              />
            ))}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#00DC82] hover:bg-[#00B368] disabled:opacity-50 text-[#0D1117] font-semibold py-2.5 rounded-lg transition-all"
            >
              {loading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>
        </div>

        <p className="text-center text-sm text-[#8B949E] mt-4">
          No account?{' '}
          <Link to="/signup" className="text-[#00DC82] hover:underline font-medium">Sign up</Link>
        </p>
      </div>
    </div>
  )
}