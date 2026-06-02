'use client'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'

export default function RootPage() {
  const router = useRouter()
  const { isAuthenticated, user } = useAuthStore()

  useEffect(() => {
    if (!isAuthenticated) {
      router.replace('/login')
      return
    }
    const role = (user as any)?.agent_role_key || user?.role || 'employee'
    const map: Record<string, string> = {
      employee:              '/dashboard/employee',
      ai_intern:             '/dashboard/agent',
      it_support_technician: '/dashboard/agent',
      junior_operations:     '/dashboard/agent',
      agent:                 '/dashboard/agent',
      admin:                 '/dashboard/admin',
      super_admin:           '/dashboard/admin',
    }
    router.replace(map[role] || '/login')
  }, [isAuthenticated, user, router])

  return (
    <div className="min-h-screen bg-gray-950 flex items-center justify-center">
      <div className="w-8 h-8 border-2 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
    </div>
  )
}
