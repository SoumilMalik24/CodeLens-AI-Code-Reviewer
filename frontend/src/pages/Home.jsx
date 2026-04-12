import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { reviewAPI } from '../api/client'
import Editor from '@monaco-editor/react'
import { Code2, GitBranch, Loader2, Zap, GitPullRequest } from 'lucide-react'

export default function Home() {
  const [tab, setTab] = useState('code')  // 'code' or 'repo'
  const [code, setCode] = useState('// Paste your code here...\n')
  const [language, setLanguage] = useState('python')
  const [repoUrl, setRepoUrl] = useState('')
  const [problem, setProblem] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const { user } = useAuth()
  const navigate = useNavigate()

  const handleCodeReview = async () => {
    if (!code.trim() || code === '// Paste your code here...\n') return
    setError('')
    setLoading(true)
    try {
      const res = await reviewAPI.submitCode({ code, language })
      navigate(`/results/${res.data.review_id}`, { state: { result: res.data } })
    } catch (err) {
      setError(err.response?.data?.detail || 'Review failed')
    } finally {
      setLoading(false)
    }
  }

  const handleRepoReview = async () => {
    if (!repoUrl.trim()) return
    setError('')
    setLoading(true)
    try {
      const res = await reviewAPI.submitRepo({ repo_url: repoUrl, problem })
      navigate(`/repo-results/${res.data.job_id}`)
    } catch (err) {
      setError(err.response?.data?.detail || 'Repo review failed')
    } finally {
      setLoading(false)
    }
  }

  const languages = ['python', 'javascript', 'typescript', 'java', 'go', 'rust', 'cpp', 'ruby']

  return (
    <div className="min-h-screen bg-[#0D1117] pb-20">
      <div className="max-w-5xl mx-auto px-6 pt-10">

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-[#E6EDF3] mb-1">Code Review</h1>
          <p className="text-[#8B949E]">Paste code or link a repo — AI agents handle the rest</p>
        </div>

        {/* Tab switcher */}
        <div className="flex gap-1 bg-[#161B22] border border-[#30363D] rounded-xl p-1 w-fit mb-6">
          {[
            { key: 'code', label: 'Code snippet', icon: <Code2 size={14}/> },
            { key: 'repo', label: 'GitHub repo', icon: <GitBranch size={14}/> },
          ].map(t => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                tab === t.key
                  ? 'bg-[#00DC82] text-[#0D1117]'
                  : 'text-[#8B949E] hover:text-[#E6EDF3]'
              }`}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 text-sm px-4 py-3 rounded-xl mb-4">
            {error}
          </div>
        )}

        {/* Code tab */}
        {tab === 'code' && (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl overflow-hidden">
            {/* Language selector */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-[#30363D]">
              <div className="flex gap-1.5">
                <div className="w-3 h-3 rounded-full bg-[#FF5F57]"/>
                <div className="w-3 h-3 rounded-full bg-[#FFBD2E]"/>
                <div className="w-3 h-3 rounded-full bg-[#28C840]"/>
              </div>
              <select
                value={language}
                onChange={e => setLanguage(e.target.value)}
                className="bg-[#0D1117] border border-[#30363D] text-[#E6EDF3] text-xs px-2 py-1 rounded-lg focus:outline-none focus:border-[#00DC82]"
              >
                {languages.map(l => (
                  <option key={l} value={l}>{l}</option>
                ))}
              </select>
            </div>

            {/* Monaco Editor — this is the VS Code editor embedded in React */}
            <Editor
              height="400px"
              language={language}
              value={code}
              onChange={val => setCode(val || '')}
              theme="vs-dark"
              options={{
                fontSize: 14,
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                padding: { top: 16 },
                lineNumbers: 'on',
              }}
            />

            <div className="px-4 py-3 border-t border-[#30363D] flex justify-end">
              <button
                onClick={handleCodeReview}
                disabled={loading}
                className="flex items-center gap-2 bg-[#00DC82] hover:bg-[#00B368] disabled:opacity-50 text-[#0D1117] font-semibold px-6 py-2.5 rounded-xl transition-all"
              >
                {loading ? <Loader2 size={16} className="animate-spin" /> : <Zap size={16} />}
                {loading ? 'Reviewing...' : 'Review code'}
              </button>
            </div>
          </div>
        )}

        {/* Repo tab */}
        {tab === 'repo' && (
          <div className="bg-[#161B22] border border-[#30363D] rounded-xl p-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-[#E6EDF3] mb-2">
                GitHub repo URL
              </label>
              <div className="flex items-center gap-2 bg-[#0D1117] border border-[#30363D] rounded-xl px-3 focus-within:border-[#00DC82] transition-all">
                <GitBranch size={16} className="text-[#8B949E] shrink-0" />
                <input
                  type="text"
                  value={repoUrl}
                  onChange={e => setRepoUrl(e.target.value)}
                  placeholder="https://github.com/username/repo"
                  className="flex-1 bg-transparent text-[#E6EDF3] placeholder-[#8B949E] py-3 focus:outline-none text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-[#E6EDF3] mb-2">
                Problem description
                <span className="text-[#8B949E] font-normal ml-2">(optional)</span>
              </label>
              <textarea
                value={problem}
                onChange={e => setProblem(e.target.value)}
                placeholder="Describe what's going wrong... e.g. 'users can't login after token refresh'"
                rows={3}
                className="w-full bg-[#0D1117] border border-[#30363D] text-[#E6EDF3] placeholder-[#8B949E] px-3 py-3 rounded-xl focus:outline-none focus:border-[#00DC82] transition-all text-sm resize-none"
              />
              <p className="text-xs text-[#8B949E] mt-1">
                If provided, agents focus on files related to this problem.
              </p>
            </div>

            <div className="bg-[#0D1117] border border-[#30363D] rounded-xl p-4">
              <p className="text-xs text-[#8B949E] leading-relaxed">
                <span className="text-[#00DC82] font-medium">What happens:</span> Agents review up to 20 key files,
                generate fixes, fork your repo, push changes to a new branch,
                and open a PR. Takes 3–10 minutes depending on repo size.
              </p>
            </div>

            <div className="flex justify-end">
              <button
                onClick={handleRepoReview}
                disabled={loading || !repoUrl.trim()}
                className="flex items-center gap-2 bg-[#00DC82] hover:bg-[#00B368] disabled:opacity-50 text-[#0D1117] font-semibold px-6 py-2.5 rounded-xl transition-all"
              >
                {loading ? <Loader2 size={16} className="animate-spin" /> : <GitPullRequest size={16} />}
                {loading ? 'Starting review...' : 'Review repo + create PR'}
              </button>
            </div>
          </div>
        )}

        {/* How it works quick ref */}
        <div className="grid md:grid-cols-4 gap-3 mt-8">
          {[
            { icon: '🐛', label: 'Bugs' },
            { icon: '🔒', label: 'Security' },
            { icon: '⚡', label: 'Performance' },
            { icon: '📐', label: 'Best practices' },
          ].map(a => (
            <div key={a.label} className="bg-[#161B22] border border-[#30363D] rounded-xl px-4 py-3 flex items-center gap-3">
              <span className="text-lg">{a.icon}</span>
              <span className="text-sm text-[#8B949E]">{a.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}