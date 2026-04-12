import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Code2, History, LayoutDashboard, LogOut, GitBranch } from 'lucide-react'

export default function Navbar() {
  const { isLoggedIn, isAdmin, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <nav className="sticky top-0 z-50 bg-[#0D1117] border-b border-[#30363D]">
      <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
        <Link to={isLoggedIn ? "/home" : "/"} className="flex items-center gap-2">
          <div className="w-7 h-7 bg-[#00DC82] rounded-md flex items-center justify-center">
            <Code2 size={14} className="text-[#0D1117]" />
          </div>
          <span className="font-bold text-[#E6EDF3] tracking-tight">
            AI<span className="text-[#00DC82]">Review</span>
          </span>
        </Link>

        {isLoggedIn && (
          <div className="flex items-center gap-1">
            <Link to="/history" className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-[#8B949E] hover:text-[#E6EDF3] hover:bg-[#161B22] transition-all">
              <History size={14} />
              History
            </Link>
            {isAdmin && (
              <Link to="/admin" className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-[#8B949E] hover:text-[#E6EDF3] hover:bg-[#161B22] transition-all">
                <LayoutDashboard size={14} />
                Admin
              </Link>
            )}
            <button
              onClick={() => { logout(); navigate('/') }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-[#8B949E] hover:text-red-400 hover:bg-[#161B22] transition-all"
            >
              <LogOut size={14} />
              Logout
            </button>
          </div>
        )}
      </div>
    </nav>
  )
}