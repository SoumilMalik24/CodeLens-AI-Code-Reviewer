import { useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function AuthCallback() {
  const [params] = useSearchParams()
  const { login } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    const access_token = params.get('access_token')
    const refresh_token = params.get('refresh_token')
    const role = params.get('role')

    if (access_token && refresh_token) {
      // Store tokens in localStorage and update auth state
      login({ access_token, refresh_token, role })
      navigate('/home', { replace: true })
    } else {
      // Missing tokens — something went wrong upstream
      navigate('/login?error=oauth_failed', { replace: true })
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