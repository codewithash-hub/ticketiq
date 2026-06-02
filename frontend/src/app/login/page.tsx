'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { Zap, Mail, Lock, Eye, EyeOff, AlertCircle, Cpu } from 'lucide-react'
import toast from 'react-hot-toast'
import { authApi } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

const DEMO_ACCOUNTS = [
  { label: 'Admin',       email: 'admin@ticketiq.com',            pw: 'Admin@1234',    color: 'border-blue-500/30',   badge: 'Oversees all',      badgeColor: 'text-blue-400' },
  { label: 'AI Intern',   email: 'ai.intern@ticketiq.com',        pw: 'Agent@1234',    color: 'border-purple-500/30', badge: 'Handles HR',         badgeColor: 'text-purple-400' },
  { label: 'IT Support',  email: 'it.agent@ticketiq.com',         pw: 'Agent@1234',    color: 'border-blue-500/30',   badge: 'IT + Finance',      badgeColor: 'text-blue-400' },
  { label: 'Jr Ops',      email: 'ops.agent@ticketiq.com',        pw: 'Agent@1234',    color: 'border-amber-500/30',  badge: 'Operations',         badgeColor: 'text-amber-400' },
  { label: 'Employee',    email: 'employee@ticketiq.com',         pw: 'Employee@1234', color: 'border-cyan-500/30',   badge: 'Submit tickets',    badgeColor: 'text-cyan-400' },
]

export default function LoginPage() {
  const router = useRouter()
  const { setAuth } = useAuthStore()
  const [email, setEmail]       = useState('')
  const [password, setPassword] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState('')

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { data } = await authApi.login(email, password)
      setAuth(data.user, data.access_token, data.refresh_token)
      toast.success(`Welcome back, ${data.user.full_name}!`)
      router.push(data.redirect_url)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid credentials. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-950 flex items-center justify-center p-4 relative overflow-hidden">
      <div className="absolute inset-0 bg-[linear-gradient(rgba(59,130,246,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(59,130,246,0.03)_1px,transparent_1px)] bg-[size:64px_64px]" />
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-blue-600/5 rounded-full blur-3xl" />
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-600/5 rounded-full blur-3xl" />

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="w-full max-w-md"
      >
        <div className="flex items-center gap-3 mb-8 justify-center">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
            <Zap className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">TicketIQ</h1>
            <p className="text-xs text-gray-500">Enterprise Edition</p>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-8">
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-white mb-1">Sign in</h2>
            <p className="text-gray-400 text-sm">Access your enterprise support dashboard</p>
          </div>

          {error && (
            <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
              className="flex items-center gap-2 bg-red-500/10 border border-red-500/30 rounded-lg p-3 mb-4">
              <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
              <p className="text-red-400 text-sm">{error}</p>
            </motion.div>
          )}

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Email address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                  required placeholder="you@company.com"
                  className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-10 pr-4 py-3 text-white text-sm placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 transition" />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
                <input type={showPass ? 'text' : 'password'} value={password}
                  onChange={(e) => setPassword(e.target.value)} required placeholder="••••••••"
                  className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-10 pr-12 py-3 text-white text-sm placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 transition" />
                <button type="button" onClick={() => setShowPass(!showPass)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300">
                  {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
            <button type="submit" disabled={loading}
              className="w-full bg-blue-600 hover:bg-blue-500 disabled:bg-blue-800 text-white rounded-lg py-3 font-medium text-sm transition flex items-center justify-center gap-2">
              {loading
                ? <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Signing in...</>
                : 'Sign in'}
            </button>
          </form>

          {/* Demo accounts */}
          <div className="mt-6 pt-6 border-t border-gray-800">
            <p className="text-xs text-gray-500 mb-3 text-center flex items-center justify-center gap-1">
              <Cpu className="w-3 h-3" /> Demo accounts
            </p>
            <div className="grid grid-cols-1 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button key={acc.label}
                  onClick={() => { setEmail(acc.email); setPassword(acc.pw) }}
                  className={`flex items-center justify-between text-xs bg-gray-900/60 hover:bg-gray-800 border rounded-lg px-3 py-2 text-gray-400 hover:text-gray-200 transition ${acc.color}`}>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-gray-200 w-20 text-left">{acc.label}</span>
                    <span className="text-gray-600">{acc.email}</span>
                  </div>
                  <span className={`text-xs font-medium ${acc.badgeColor}`}>{acc.badge}</span>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-center gap-2 mt-6">
          <Cpu className="w-3 h-3 text-blue-500" />
          <p className="text-xs text-gray-600">Powered by GROQ AI · LLaMA 3 · Smart Routing</p>
        </div>
      </motion.div>
    </div>
  )
}
