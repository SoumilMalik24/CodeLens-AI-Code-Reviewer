import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { authAPI } from '../api/client'
import { Code2, GitBranch } from 'lucide-react'

export default function Signup() {
  const [form, setForm] = useState({ email: '', password: '', full_name: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await authAPI.signup(form)
      login(res.data)
      navigate('/home')
    } catch (err) {
      setError(err.response?.data?.detail || 'Signup failed')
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

  return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 bg-[#00DC82] rounded-xl mb-4">
            <Code2 size={22} className="text-[#0D1117]" />
          </div>
          <h1 className="text-2xl font-bold text-[#E6EDF3] mb-1">Create account</h1>
          <p className="text-[#8B949E] text-sm">Start reviewing code with AI</p>
        </div>

        <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-6">
          <button
            onClick={handleGithub}
            className="w-full flex items-center justify-center gap-2 bg-[#E6EDF3] hover:bg-white text-[#0D1117] font-semibold py-2.5 rounded-lg transition-all mb-4"
          >
            <GitBranch size={18} />
            Sign up with GitHub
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
              { name: 'full_name', type: 'text', placeholder: 'Full name' },
              { name: 'email', type: 'email', placeholder: 'Email' },
              { name: 'password', type: 'password', placeholder: 'Password' },
            ].map(f => (
              <input
                key={f.name}
                type={f.type}
                name={f.name}
                placeholder={f.placeholder}
                value={form[f.name]}
                onChange={e => setForm({ ...form, [e.target.name]: e.target.value })}
                required
                className="w-full bg-[#0D1117] border border-[#30363D] text-[#E6EDF3] placeholder-[#8B949E] px-3 py-2.5 rounded-lg focus:outline-none focus:border-[#00DC82] transition-all text-sm"
              />
            ))}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#00DC82] hover:bg-[#00B368] disabled:opacity-50 text-[#0D1117] font-semibold py-2.5 rounded-lg transition-all"
            >
              {loading ? 'Creating account...' : 'Create account'}
            </button>
          </form>
        </div>

        <p className="text-center text-sm text-[#8B949E] mt-4">
          Already have an account?{' '}
          <Link to="/login" className="text-[#00DC82] hover:underline font-medium">Sign in</Link>
        </p>
      </div>
    </div>
  )
}