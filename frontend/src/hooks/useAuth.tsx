import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

import { api, ApiError, SESSION_EXPIRED } from '../services/api'
import type { Session, User } from '../types/api'

export type Registration = Pick<User, 'role' | 'full_name' | 'email' | 'student_id' | 'phone'> & {
  password: string
}

interface Auth {
  user: User | null
  unread: number
  loading: boolean
  /** True after the server stopped accepting the session. */
  expired: boolean
  login: (email: string, password: string) => Promise<User>
  register: (details: Registration) => Promise<User>
  logout: () => Promise<void>
}

const AuthContext = createContext<Auth | null>(null)
const KEY = ['session']

export function AuthProvider({ children }: { children: ReactNode }) {
  const client = useQueryClient()
  const [expired, setExpired] = useState(false)
  const session = useQuery({
    queryKey: KEY,
    queryFn: async () => {
      try {
        return await api<Session>('/auth/me')
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
  })

  useEffect(() => {
    const onExpired = () => {
      setExpired(true)
      client.setQueryData(KEY, null)
    }
    window.addEventListener(SESSION_EXPIRED, onExpired)
    return () => window.removeEventListener(SESSION_EXPIRED, onExpired)
  }, [client])

  const value = useMemo<Auth>(() => {
    // Forget another account's records. The session query itself must survive, because
    // this component is subscribed to it.
    const forgetRecords = () =>
      client.removeQueries({ predicate: (query) => query.queryKey[0] !== KEY[0] })
    const start = (next: Session) => {
      forgetRecords()
      client.setQueryData(KEY, next)
      setExpired(false)
      return next.user
    }
    return {
      user: session.data?.user ?? null,
      unread: session.data?.unread_notifications ?? 0,
      loading: session.isPending,
      expired,
      login: async (email, password) =>
        start(await api<Session>('/auth/login', 'POST', { email, password })),
      register: async (details) =>
        start(await api<Session>('/auth/register', 'POST', details)),
      logout: async () => {
        await api('/auth/logout', 'POST')
        forgetRecords()
        client.setQueryData(KEY, null)
        setExpired(false)
      },
    }
  }, [client, session.data, session.isPending, expired])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): Auth {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}

export const homeFor = (user: User) => `/${user.role}`
