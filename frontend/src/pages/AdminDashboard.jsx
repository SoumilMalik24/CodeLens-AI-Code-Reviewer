import { useState, useEffect } from 'react'
import { adminAPI } from '../api/client'
import { Loader2, Users, Code2, DollarSign, TrendingUp, ChevronDown } from 'lucide-react'

export default function AdminDashboard() {
  const [tab, setTab] = useState('overview')
  const [stats, setStats] = useState(null)
  const [users, setUsers] = useState([])
  const [reviews, setReviews] = useState([])
  const [loading, setLoading] = useState(true)
  const [updatingRole, setUpdatingRole] = useState(null)

  useEffect(() => {
    Promise.all([
      adminAPI.getStats(),
      adminAPI.getUsers(),
      adminAPI.getReviews(),
    ]).then(([s, u, r]) => {
      setStats(s.data)
      setUsers(u.data.users || [])
      setReviews(r.data.reviews || [])
    }).catch(console.error)
    .finally(() => setLoading(false))
  }, [])

  const handleRoleChange = async (userId, role) => {
    setUpdatingRole(userId)
    try {
      await adminAPI.updateRole(userId, role)
      setUsers(users.map(u => u.id === userId ? { ...u, role } : u))
    } catch (e) {
      console.error(e)
    } finally {
      setUpdatingRole(null)
    }
  }

  if (loading) return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center">
      <Loader2 size={24} className="animate-spin text-[#00DC82]" />
    </div>
  )

  return (
    <div className="min-h-screen bg-[#0D1117] pb-20">
      <div className="max-w-6xl mx-auto px-6 pt-10">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-[#E6EDF3] mb-1">Admin</h1>
          <p className="text-[#8B949E]">Platform overview</p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-[#161B22] border border-[#30363D] rounded-xl p-1 w-fit mb-8">
          {['overview', 'users', 'reviews'].map(t => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all capitalize ${
                tab === t ? 'bg-[#00DC82] text-[#0D1117]' : 'text-[#8B949E] hover:text-[#E6EDF3]'
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Overview */}
        {tab === 'overview' && stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { icon: <Users size={18} className="text-[#00DC82]" />, label: 'Total users', value: stats.total_users },
              { icon: <Code2 size={18} className="text-[#00DC82]" />, label: 'Total reviews', value: stats.total_reviews },
              { icon: <DollarSign size={18} className="text-[#00DC82]" />, label: 'Total spend', value: `$${stats.total_cost_usd?.toFixed(3)}` },
              { icon: <TrendingUp size={18} className="text-[#00DC82]" />, label: 'Avg score', value: Math.round(stats.avg_overall_score || 0) },
            ].map(s => (
              <div key={s.label} className="bg-[#161B22] border border-[#30363D] rounded-xl p-5">
                <div className="w-9 h-9 bg-[#00DC82]/10 rounded-xl flex items-center justify-center mb-3">
                  {s.icon}
                </div>
                <p className="text-2xl font-black text-[#E6EDF3] mb-1">{s.value}</p>
                <p className="text-xs text-[#8B949E]">{s.label}</p>
              </div>
            ))}
          </div>
        )}

        {/* Users */}
        {tab === 'users' && (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-[#30363D]">
              <h2 className="font-semibold text-[#E6EDF3]">Users ({users.length})</h2>
            </div>
            <div className="divide-y divide-[#21262D]">
              {users.map(u => (
                <div key={u.id} className="px-6 py-4 flex items-center justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-[#E6EDF3] text-sm">{u.full_name || 'No name'}</p>
                    <p className="text-xs text-[#8B949E] truncate">{u.email}</p>
                  </div>
                  <div className="relative shrink-0">
                    <select
                      value={u.role}
                      onChange={e => handleRoleChange(u.id, e.target.value)}
                      disabled={updatingRole === u.id}
                      className="appearance-none bg-[#0D1117] border border-[#30363D] text-[#E6EDF3] text-xs px-3 py-1.5 pr-7 rounded-lg focus:outline-none focus:border-[#00DC82] cursor-pointer disabled:opacity-50"
                    >
                      <option value="guest">Guest</option>
                      <option value="developer">Developer</option>
                      <option value="admin">Admin</option>
                    </select>
                    {updatingRole === u.id
                      ? <Loader2 size={11} className="animate-spin absolute right-2 top-2 text-[#8B949E]" />
                      : <ChevronDown size={11} className="absolute right-2 top-2 text-[#8B949E] pointer-events-none" />
                    }
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Reviews */}
        {tab === 'reviews' && (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-[#30363D]">
              <h2 className="font-semibold text-[#E6EDF3]">Reviews ({reviews.length})</h2>
            </div>
            <div className="divide-y divide-[#21262D]">
              {reviews.map(r => (
                <div key={r.id} className="px-6 py-4 flex items-center justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-[#E6EDF3] truncate">{r.pr_url || `${r.language} snippet`}</p>
                    <div className="flex items-center gap-3 mt-1">
                      <span className={`text-xs font-semibold ${
                        r.status === 'completed' ? 'text-[#00DC82]' :
                        r.status === 'failed' ? 'text-red-400' : 'text-[#8B949E]'
                      }`}>{r.status}</span>
                      {r.overall_score != null && (
                        <span className="text-xs text-[#8B949E]">Score: {Math.round(r.overall_score)}</span>
                      )}
                      {r.total_cost_usd && (
                        <span className="text-xs text-[#8B949E]">${r.total_cost_usd.toFixed(4)}</span>
                      )}
                    </div>
                  </div>
                  <span className="text-xs text-[#8B949E] shrink-0">
                    {new Date(r.created_at).toLocaleDateString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}