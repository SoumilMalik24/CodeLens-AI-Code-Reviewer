import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { historyAPI } from '../api/client'
import { Loader2, ArrowRight, CheckCircle, XCircle, Clock, GitPullRequest, Code2 } from 'lucide-react'

function StatusBadge({ status }) {
  const s = {
    completed: 'text-[#00DC82] bg-[#00DC82]/10 border-[#00DC82]/20',
    failed: 'text-red-400 bg-red-500/10 border-red-500/20',
    running: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    pending: 'text-[#8B949E] bg-[#21262D] border-[#30363D]',
  }[status] || 'text-[#8B949E] bg-[#21262D] border-[#30363D]'

  return (
    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${s}`}>
      {status}
    </span>
  )
}

export default function History() {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    historyAPI.getHistory()
      .then(res => setHistory(res.data.history || []))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center">
      <Loader2 size={24} className="animate-spin text-[#00DC82]" />
    </div>
  )

  return (
    <div className="min-h-screen bg-[#0D1117] pb-20">
      <div className="max-w-3xl mx-auto px-6 pt-10">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-[#E6EDF3] mb-1">History</h1>
          <p className="text-[#8B949E]">All your past code reviews</p>
        </div>

        {history.length === 0 ? (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-12 text-center">
            <Code2 size={32} className="text-[#30363D] mx-auto mb-4" />
            <p className="text-[#8B949E]">No reviews yet</p>
            <button
              onClick={() => navigate('/home')}
              className="mt-4 bg-[#00DC82] text-[#0D1117] font-semibold px-6 py-2.5 rounded-xl hover:bg-[#00B368] transition-all"
            >
              Start reviewing
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {history.map(r => (
              <div
                key={r.id}
                onClick={() => r.status === 'completed' && navigate(
                  r.pr_url ? `/repo-results/${r.id}` : `/results/${r.id}`
                )}
                className={`bg-[#161B22] border border-[#30363D] rounded-xl p-5 flex items-center justify-between gap-4 transition-all ${
                  r.status === 'completed' ? 'hover:border-[#00DC82]/40 cursor-pointer' : 'opacity-70'
                }`}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    {r.pr_url
                      ? <GitPullRequest size={14} className="text-[#8B949E] shrink-0" />
                      : <Code2 size={14} className="text-[#8B949E] shrink-0" />
                    }
                    <p className="text-sm font-medium text-[#E6EDF3] truncate">
                      {r.pr_url || `${r.language} snippet`}
                    </p>
                  </div>
                  <div className="flex items-center gap-3 flex-wrap">
                    <StatusBadge status={r.status} />
                    {r.overall_score != null && (
                      <span className="text-xs text-[#8B949E]">Score: {Math.round(r.overall_score)}</span>
                    )}
                    {r.total_cost_usd && (
                      <span className="text-xs text-[#8B949E]">${r.total_cost_usd.toFixed(4)}</span>
                    )}
                    <span className="text-xs text-[#8B949E]">
                      {new Date(r.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
                {r.status === 'completed' && (
                  <ArrowRight size={16} className="text-[#30363D] shrink-0" />
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}