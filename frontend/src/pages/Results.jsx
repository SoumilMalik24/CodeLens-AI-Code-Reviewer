import { useParams, useLocation, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { reviewAPI } from '../api/client'
import { ArrowLeft, ChevronDown, ChevronUp, ThumbsUp, ThumbsDown, CheckCircle } from 'lucide-react'

function ScoreRing({ score, label, color }) {
  const c = color || (score >= 80 ? '#00DC82' : score >= 60 ? '#F59E0B' : '#EF4444')
  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative w-16 h-16">
        <svg viewBox="0 0 36 36" className="w-16 h-16 -rotate-90">
          <circle cx="18" cy="18" r="15.9" fill="none" stroke="#21262D" strokeWidth="3"/>
          <circle
            cx="18" cy="18" r="15.9" fill="none"
            stroke={c} strokeWidth="3"
            strokeDasharray={`${score} ${100 - score}`}
            strokeLinecap="round"
          />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center text-sm font-bold text-[#E6EDF3]">
          {score}
        </span>
      </div>
      <span className="text-xs text-[#8B949E]">{label}</span>
    </div>
  )
}

function FindingCard({ finding, onFeedback }) {
  const [open, setOpen] = useState(false)
  const [feedback, setFeedback] = useState(finding.user_feedback || null)

  const severityColor = {
    critical: 'text-red-400 bg-red-500/10 border-red-500/20',
    warning: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20',
    info: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
  }[finding.severity] || 'text-[#8B949E] bg-[#21262D] border-[#30363D]'

  const handleFeedback = async (type) => {
    setFeedback(type)
    try {
      await reviewAPI.submitFeedback({ finding_id: finding.id, feedback: type })
    } catch (e) {
      console.error(e)
    }
  }

  return (
    <div className="bg-[#161B22] border border-[#30363D] rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-3 p-4 hover:bg-[#21262D] transition-all text-left"
      >
        <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${severityColor} shrink-0`}>
          {finding.severity}
        </span>
        <span className="flex-1 text-sm font-medium text-[#E6EDF3] truncate">{finding.title}</span>
        {finding.line_number && (
          <span className="text-xs text-[#8B949E] shrink-0">line {finding.line_number}</span>
        )}
        {open ? <ChevronUp size={14} className="text-[#8B949E] shrink-0"/> : <ChevronDown size={14} className="text-[#8B949E] shrink-0"/>}
      </button>

      {open && (
        <div className="px-4 pb-4 border-t border-[#30363D] space-y-3 pt-3">
          <p className="text-sm text-[#8B949E] leading-relaxed">{finding.description}</p>

          {finding.fix_suggestion && (
            <div>
              <p className="text-xs font-semibold text-[#00DC82] mb-1 uppercase tracking-wide">Suggested fix</p>
              <pre className="bg-[#0D1117] border border-[#30363D] rounded-lg p-3 text-xs text-[#E6EDF3] overflow-x-auto whitespace-pre-wrap">
                {finding.fix_suggestion}
              </pre>
            </div>
          )}

          <div className="flex items-center gap-2 pt-1">
            <span className="text-xs text-[#8B949E]">Was this helpful?</span>
            <button
              onClick={() => handleFeedback('helpful')}
              className={`p-1.5 rounded-lg transition-all ${feedback === 'helpful' ? 'bg-[#00DC82]/20 text-[#00DC82]' : 'text-[#8B949E] hover:text-[#00DC82]'}`}
            >
              <ThumbsUp size={13} />
            </button>
            <button
              onClick={() => handleFeedback('not_helpful')}
              className={`p-1.5 rounded-lg transition-all ${feedback === 'not_helpful' ? 'bg-red-500/20 text-red-400' : 'text-[#8B949E] hover:text-red-400'}`}
            >
              <ThumbsDown size={13} />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default function Results() {
  const { reviewId } = useParams()
  const { state } = useLocation()
  const navigate = useNavigate()

  // Result comes from navigation state — no need to refetch
  const result = state?.result
  if (!result) {
    navigate('/home')
    return null
  }

  const agentSections = [
    { key: 'bug', label: '🐛 Bugs', score: result.scores?.bug },
    { key: 'security', label: '🔒 Security', score: result.scores?.security },
    { key: 'performance', label: '⚡ Performance', score: result.scores?.performance },
    { key: 'best_practice', label: '📐 Best practices', score: result.scores?.best_practice },
  ]

  return (
    <div className="min-h-screen bg-[#0D1117] pb-20">
      <div className="max-w-4xl mx-auto px-6 pt-10">

        <button
          onClick={() => navigate('/home')}
          className="flex items-center gap-2 text-sm text-[#8B949E] hover:text-[#E6EDF3] transition-colors mb-8"
        >
          <ArrowLeft size={14} />
          New review
        </button>

        {/* Score header */}
        <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-6 mb-6">
          <div className="flex items-center gap-2 mb-4">
            <CheckCircle size={16} className="text-[#00DC82]" />
            <span className="text-xs font-semibold text-[#00DC82] uppercase tracking-wide">Review complete</span>
          </div>
          <div className="flex items-center gap-8 flex-wrap">
            <div>
              <div className="text-5xl font-black text-[#E6EDF3] mb-1">
                {Math.round(result.overall_score)}
              </div>
              <div className="text-sm text-[#8B949E]">Overall score</div>
            </div>
            <div className="flex gap-6">
              <ScoreRing score={Math.round(result.scores?.bug || 0)} label="Bugs" />
              <ScoreRing score={Math.round(result.scores?.security || 0)} label="Security" />
              <ScoreRing score={Math.round(result.scores?.performance || 0)} label="Performance" />
              <ScoreRing score={Math.round(result.scores?.best_practice || 0)} label="Practices" />
            </div>
            <div className="ml-auto">
              <span className="bg-[#21262D] border border-[#30363D] text-[#8B949E] text-xs px-3 py-1.5 rounded-lg">
                {result.language}
              </span>
            </div>
          </div>
        </div>

        {/* Per-agent findings */}
        {agentSections.map(section => {
          const findings = result.findings?.[section.key] || []
          const summary = result.summaries?.[section.key] || ''
          if (findings.length === 0 && !summary) return null

          return (
            <div key={section.key} className="mb-6">
              <div className="flex items-center justify-between mb-3">
                <h2 className="font-semibold text-[#E6EDF3] flex items-center gap-2">
                  {section.label}
                  <span className="text-xs text-[#8B949E] font-normal">
                    {findings.length} issue{findings.length !== 1 ? 's' : ''}
                  </span>
                </h2>
                <span className="text-sm font-bold" style={{
                  color: (section.score || 0) >= 80 ? '#00DC82' : (section.score || 0) >= 60 ? '#F59E0B' : '#EF4444'
                }}>
                  {Math.round(section.score || 0)}/100
                </span>
              </div>

              {summary && (
                <p className="text-sm text-[#8B949E] mb-3 leading-relaxed">{summary}</p>
              )}

              <div className="space-y-2">
                {findings.map((f, i) => (
                  <FindingCard key={i} finding={{ ...f, id: `${reviewId}-${section.key}-${i}` }} />
                ))}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}