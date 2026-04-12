import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { reviewAPI } from '../api/client'
import {
  Loader2, CheckCircle, XCircle, GitPullRequest,
  ArrowLeft, ExternalLink, ChevronDown, ChevronRight,
  AlertTriangle, AlertCircle, Info, Wrench, ShieldAlert, Zap, Code2
} from 'lucide-react'

const SEVERITY_CONFIG = {
  critical: { icon: AlertCircle, color: '#EF4444', bg: 'rgba(239,68,68,0.08)', label: 'Critical' },
  warning:  { icon: AlertTriangle, color: '#F59E0B', bg: 'rgba(245,158,11,0.08)', label: 'Warning' },
  info:     { icon: Info, color: '#60A5FA', bg: 'rgba(96,165,250,0.08)', label: 'Info' },
}

const CATEGORY_ICON = {
  bug:          <AlertCircle size={12} />,
  security:     <ShieldAlert size={12} />,
  performance:  <Zap size={12} />,
  best_practice:<Code2 size={12} />,
}

function ScoreBadge({ score }) {
  const s = Math.round(score || 0)
  const color = s >= 80 ? '#00DC82' : s >= 60 ? '#F59E0B' : '#EF4444'
  return (
    <span style={{ color, border: `1px solid ${color}33`, background: `${color}11` }}
      className="px-2 py-0.5 rounded-full text-xs font-bold">
      {s}
    </span>
  )
}

function IssueCard({ issue }) {
  const [open, setOpen] = useState(false)
  const cfg = SEVERITY_CONFIG[issue.severity] || SEVERITY_CONFIG.info
  const Icon = cfg.icon
  return (
    <div style={{ background: cfg.bg, borderLeft: `3px solid ${cfg.color}` }}
      className="rounded-r-lg mb-2 overflow-hidden">
      <button onClick={() => setOpen(o => !o)}
        className="w-full flex items-start gap-3 p-3 text-left">
        <Icon size={15} style={{ color: cfg.color }} className="mt-0.5 shrink-0" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-semibold text-[#E6EDF3]">{issue.title}</span>
            {issue.line_number && (
              <span className="text-xs text-[#8B949E] font-mono">Line {issue.line_number}</span>
            )}
            <span className="text-xs px-1.5 py-0.5 rounded bg-[#30363D] text-[#8B949E] flex items-center gap-1">
              {CATEGORY_ICON[issue.category]}
              {issue.category?.replace('_', ' ')}
            </span>
          </div>
          <p className="text-xs text-[#8B949E] mt-0.5 line-clamp-2">{issue.description}</p>
        </div>
        {open ? <ChevronDown size={14} className="text-[#8B949E] shrink-0 mt-1" />
               : <ChevronRight size={14} className="text-[#8B949E] shrink-0 mt-1" />}
      </button>

      {open && (
        <div className="px-4 pb-3 space-y-2 border-t border-[#30363D]/40 pt-2">
          <p className="text-xs text-[#8B949E] leading-relaxed">{issue.description}</p>
          {issue.fix_suggestion && (
            <div>
              <div className="flex items-center gap-1.5 mb-1">
                <Wrench size={11} className="text-[#00DC82]" />
                <span className="text-xs font-semibold text-[#00DC82]">Fix applied</span>
              </div>
              <pre className="text-xs bg-[#0D1117] p-3 rounded-lg overflow-x-auto text-[#8B949E] whitespace-pre-wrap">
                {issue.fix_suggestion}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function FileReviewSection({ filePath, summary, review }) {
  const [open, setOpen] = useState(false)
  const issues = review?.issues || []
  const criticalCount = issues.filter(i => i.severity === 'critical').length
  const warningCount = issues.filter(i => i.severity === 'warning').length

  return (
    <div className="border border-[#30363D] rounded-xl overflow-hidden mb-3">
      <button onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 px-4 py-3 bg-[#161B22] hover:bg-[#1C2128] transition-colors text-left">
        <div className="flex-1 min-w-0">
          <p className="text-sm font-mono text-[#E6EDF3] truncate">{filePath}</p>
          <div className="flex items-center gap-3 mt-0.5">
            {criticalCount > 0 && (
              <span className="text-xs text-[#EF4444]">● {criticalCount} critical</span>
            )}
            {warningCount > 0 && (
              <span className="text-xs text-[#F59E0B]">● {warningCount} warning</span>
            )}
            {issues.length === 0 && (
              <span className="text-xs text-[#00DC82]">✓ No issues</span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {summary?.bug_score != null && <ScoreBadge score={summary.bug_score} />}
          {open ? <ChevronDown size={14} className="text-[#8B949E]" />
                 : <ChevronRight size={14} className="text-[#8B949E]" />}
        </div>
      </button>

      {open && (
        <div className="bg-[#0D1117] p-4">
          {review?.summary && (
            <p className="text-sm text-[#8B949E] mb-3 leading-relaxed border-b border-[#21262D] pb-3">
              {review.summary}
            </p>
          )}
          {issues.length > 0
            ? issues.map((issue, i) => <IssueCard key={i} issue={issue} />)
            : <p className="text-sm text-[#00DC82]">✓ This file passed review with no issues.</p>
          }
        </div>
      )}
    </div>
  )
}

export default function RepoResults() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const [job, setJob] = useState(null)
  const [error, setError] = useState('')
  const pollRef = useRef(null)

  useEffect(() => {
    fetchStatus()
    pollRef.current = setInterval(fetchStatus, 8000)
    return () => clearInterval(pollRef.current)
  }, [jobId])

  const fetchStatus = async () => {
    try {
      const res = await reviewAPI.getStatus(jobId)
      setJob(res.data)
      if (['completed', 'failed'].includes(res.data.status)) {
        clearInterval(pollRef.current)
      }
    } catch {
      setError('Could not fetch status')
      clearInterval(pollRef.current)
    }
  }

  if (!job) return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center">
      <Loader2 size={28} className="animate-spin text-[#00DC82]" />
    </div>
  )

  if (job.status === 'failed') return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center px-4">
      <div className="bg-[#161B22] border border-red-500/20 rounded-xl p-8 max-w-md w-full text-center">
        <XCircle size={36} className="text-red-400 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-[#E6EDF3] mb-2">Review failed</h2>
        <p className="text-[#8B949E] text-sm mb-4">{job.error_message || 'Something went wrong'}</p>
        <button onClick={() => navigate('/home')}
          className="bg-[#00DC82] text-[#0D1117] font-semibold px-6 py-2.5 rounded-xl hover:bg-[#00B368] transition-all">
          Try again
        </button>
      </div>
    </div>
  )

  if (job.status !== 'completed') return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center px-4">
      <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-8 max-w-md w-full text-center">
        <div className="w-16 h-16 bg-[#00DC82]/10 rounded-full flex items-center justify-center mx-auto mb-6">
          <Loader2 size={28} className="animate-spin text-[#00DC82]" />
        </div>
        <h2 className="text-xl font-bold text-[#E6EDF3] mb-2">Agents working...</h2>
        <p className="text-[#8B949E] text-sm mb-6">{job.current_step || 'Running AI review pipeline...'}</p>
        <div className="space-y-2 text-left">
          {[
            { label: 'Fetching repository files', done: true },
            { label: 'Running AI agents on each file', done: job.current_step?.includes('agents') || job.current_step?.includes('Pushing') || job.current_step?.includes('Creating') },
            { label: 'Pushing fixes to GitHub', done: job.current_step?.includes('Pushing') || job.current_step?.includes('Creating') },
            { label: 'Creating pull request', done: job.current_step?.includes('Creating') },
          ].map((step, i) => (
            <div key={i} className="flex items-center gap-3">
              <div className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 ${step.done ? 'bg-[#00DC82]' : 'bg-[#21262D]'}`}>
                {step.done ? <CheckCircle size={12} className="text-[#0D1117]" />
                           : <div className="w-2 h-2 rounded-full bg-[#30363D]" />}
              </div>
              <span className={`text-sm ${step.done ? 'text-[#E6EDF3]' : 'text-[#8B949E]'}`}>{step.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )

  const result = job.result || {}
  const fileReviews = result.file_reviews || {}
  const fileSummaries = result.file_summaries || {}
  const archAnalysis = result.architectural_analysis || {}

  // Total issue counts
  const allIssues = Object.values(fileReviews).flatMap(r => r.issues || [])
  const criticalTotal = allIssues.filter(i => i.severity === 'critical').length
  const warningTotal  = allIssues.filter(i => i.severity === 'warning').length

  return (
    <div className="min-h-screen bg-[#0D1117] pb-20">
      <div className="max-w-4xl mx-auto px-6 pt-10">

        <button onClick={() => navigate('/home')}
          className="flex items-center gap-2 text-sm text-[#8B949E] hover:text-[#E6EDF3] mb-8 transition-colors">
          <ArrowLeft size={14} /> New review
        </button>

        {/* PR banner */}
        <div className="bg-[#00DC82]/10 border border-[#00DC82]/30 rounded-xl p-6 mb-6">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <CheckCircle size={18} className="text-[#00DC82]" />
                <span className="font-semibold text-[#00DC82]">Pull request created</span>
              </div>
              <p className="text-[#8B949E] text-sm">
                {result.files_fixed} of {result.files_reviewed} files fixed &middot;&nbsp;
                <span className="text-[#EF4444]">{criticalTotal} critical</span> &middot;&nbsp;
                <span className="text-[#F59E0B]">{warningTotal} warning</span> issues found
              </p>
            </div>
            <a href={result.pr_url} target="_blank" rel="noopener noreferrer"
              className="inline-flex items-center gap-2 bg-[#00DC82] hover:bg-[#00B368] text-[#0D1117] font-semibold px-5 py-2 rounded-xl transition-all text-sm shrink-0">
              <GitPullRequest size={15} /> View Pull Request <ExternalLink size={12} />
            </a>
          </div>
        </div>

        {/* Architectural analysis */}
        {archAnalysis.overall_assessment && (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-6 mb-6">
            <h2 className="font-semibold text-[#E6EDF3] mb-3">🏗 Architectural assessment</h2>
            <p className="text-sm text-[#8B949E] leading-relaxed mb-4">{archAnalysis.overall_assessment}</p>
            {archAnalysis.priority_fixes?.length > 0 && (
              <>
                <p className="text-xs font-semibold text-[#00DC82] uppercase tracking-wide mb-2">Priority fixes</p>
                <div className="space-y-1">
                  {archAnalysis.priority_fixes.map((fix, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm text-[#8B949E]">
                      <span className="text-[#00DC82] font-bold mt-0.5">{i + 1}.</span>
                      <span>{fix}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        )}

        {/* Per-file breakdown with expandable issues */}
        {Object.keys(fileReviews).length > 0 && (
          <div>
            <h2 className="font-semibold text-[#E6EDF3] mb-3">
              📁 File-by-file findings
              <span className="text-[#8B949E] font-normal text-sm ml-2">
                — click a file to see issues &amp; applied fixes
              </span>
            </h2>
            {Object.entries(fileReviews).map(([path, review]) => (
              <FileReviewSection
                key={path}
                filePath={path}
                summary={fileSummaries[path]}
                review={review}
              />
            ))}
          </div>
        )}

      </div>
    </div>
  )
}