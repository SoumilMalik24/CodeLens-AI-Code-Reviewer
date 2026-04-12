import { useNavigate } from 'react-router-dom'
import { Code2, GitBranch, Shield, Zap, GitPullRequest, ArrowRight, CheckCircle } from 'lucide-react'

export default function Landing() {
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-[#0D1117] text-[#E6EDF3]">

      {/* Hero */}
      <div className="max-w-5xl mx-auto px-6 pt-24 pb-20 text-center">
        <div className="inline-flex items-center gap-2 bg-[#00DC82]/10 border border-[#00DC82]/20 px-4 py-1.5 rounded-full mb-8">
          <span className="w-2 h-2 rounded-full bg-[#00DC82] animate-pulse"/>
          <span className="text-sm text-[#00DC82] font-medium">Powered by CrewAI + LangSmith</span>
        </div>

        <h1 className="text-6xl md:text-7xl font-black leading-tight mb-6 tracking-tight">
          AI agents that
          <br />
          <span className="text-[#00DC82]">review your code.</span>
        </h1>

        <p className="text-xl text-[#8B949E] max-w-2xl mx-auto mb-10 leading-relaxed">
          Paste a snippet or link a GitHub repo. Four specialized AI agents
          check for bugs, security vulnerabilities, performance issues, and
          best practices — then open a PR with the fixes.
        </p>

        <div className="flex items-center justify-center gap-4 flex-wrap">
          <button
            onClick={() => navigate('/signup')}
            className="flex items-center gap-2 bg-[#00DC82] hover:bg-[#00B368] text-[#0D1117] font-bold px-8 py-3.5 rounded-xl transition-all"
          >
            <GitBranch size={18} />
            Start with GitHub
          </button>
          <button
            onClick={() => navigate('/login')}
            className="flex items-center gap-2 bg-[#161B22] hover:bg-[#21262D] border border-[#30363D] text-[#E6EDF3] font-medium px-8 py-3.5 rounded-xl transition-all"
          >
            Sign in
            <ArrowRight size={16} />
          </button>
        </div>
      </div>

      {/* 4 agents */}
      <div className="max-w-5xl mx-auto px-6 pb-20">
        <p className="text-center text-xs font-semibold text-[#8B949E] uppercase tracking-widest mb-8">
          4 specialized agents run in parallel
        </p>
        <div className="grid md:grid-cols-4 gap-4">
          {[
            { icon: '🐛', title: 'Bug Agent', desc: 'Logic errors, null refs, unhandled exceptions, race conditions' },
            { icon: '🔒', title: 'Security Agent', desc: 'SQL injection, XSS, hardcoded secrets, OWASP Top 10' },
            { icon: '⚡', title: 'Performance Agent', desc: 'N+1 queries, memory leaks, blocking I/O, Big-O issues' },
            { icon: '📐', title: 'Best Practices', desc: 'SOLID principles, naming, DRY, test coverage, docs' },
          ].map(a => (
            <div key={a.title} className="bg-[#161B22] border border-[#30363D] rounded-xl p-5 hover:border-[#00DC82]/40 transition-all">
              <div className="text-2xl mb-3">{a.icon}</div>
              <div className="font-semibold text-[#E6EDF3] mb-1 text-sm">{a.title}</div>
              <div className="text-xs text-[#8B949E] leading-relaxed">{a.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* How it works */}
      <div className="border-t border-[#21262D] py-20">
        <div className="max-w-4xl mx-auto px-6">
          <h2 className="text-3xl font-bold text-center mb-12">From repo to PR in minutes</h2>
          <div className="grid md:grid-cols-3 gap-8">
            {[
              { step: '01', icon: <GitBranch size={20} className="text-[#00DC82]" />, title: 'Link your repo', desc: 'Paste any public GitHub repo URL. Optionally describe the problem you are facing.' },
              { step: '02', icon: <Zap size={20} className="text-[#00DC82]" />, title: 'Agents review', desc: 'Four CrewAI agents analyze every important file. Every run is traced in LangSmith.' },
              { step: '03', icon: <GitPullRequest size={20} className="text-[#00DC82]" />, title: 'PR with fixes', desc: 'A pull request is opened on your repo with all issues fixed and explained.' },
            ].map(s => (
              <div key={s.step} className="text-center">
                <div className="w-12 h-12 bg-[#161B22] border border-[#30363D] rounded-xl flex items-center justify-center mx-auto mb-4">
                  {s.icon}
                </div>
                <div className="text-4xl font-black text-[#21262D] mb-2">{s.step}</div>
                <div className="font-semibold text-[#E6EDF3] mb-2">{s.title}</div>
                <div className="text-sm text-[#8B949E] leading-relaxed">{s.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-[#21262D] py-8">
        <div className="max-w-6xl mx-auto px-6 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 bg-[#00DC82] rounded-md flex items-center justify-center">
              <Code2 size={12} className="text-[#0D1117]" />
            </div>
            <span className="font-bold text-[#E6EDF3] text-sm">AIReview</span>
          </div>
          <p className="text-xs text-[#8B949E]">Built with CrewAI · LangSmith · FastAPI · React</p>
        </div>
      </footer>
    </div>
  )
}