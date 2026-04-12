import { useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function AuthCallback() {
  const [params] = useSearchParams()
  const { loginFromOAuth } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    const role = params.get('role')
    const github_connected = params.get('github_connected')

    if (role) {
      // OAuth flow: tokens are in HTTP-only cookies; use /auth/me to verify.
      loginFromOAuth()
        .then(() => {
          navigate('/home', { replace: true })
        })
        .catch(() => {
          // /auth/me failed — cookie was not set properly
          navigate('/login?error=oauth_failed', { replace: true })
        })
    } else {
      // No role param at all — something went wrong upstream
      navigate('/login', { replace: true })
    }
  }, [])

  return (
    <div className="min-h-screen bg-[#0D1117] flex items-center justify-center">
      <div className="text-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-[#00DC82] mx-auto mb-3"/>
        <p className="text-[#8B949E] text-sm">Completing sign in...</p>
      </div>
    </div>
  )
}