import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { ApiError, request, type Token, type User } from './api'

const key = 'servicehub.session'
type StoredSession = { token: string; expires: number }
function restore(): StoredSession | null {
  try {
    const stored = JSON.parse(sessionStorage.getItem(key) || 'null')
    if (stored?.expires > Date.now() && typeof stored.token === 'string') return stored
  } catch {
    // A malformed browser session can be discarded.
  }
  sessionStorage.removeItem(key)
  return null
}

type Auth = {
  user: User | null
  checking: boolean
  error: string
  retry: () => void
  signIn: (email: string, password: string) => Promise<User>
  signOut: () => void
  call: <T>(path: string, options?: RequestInit) => Promise<T>
}

const Session = createContext<Auth | null>(null)

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState(restore)
  const [user, setUser] = useState<User | null>(null)
  const [checking, setChecking] = useState(Boolean(session))
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const signOut = useCallback(() => {
    sessionStorage.removeItem(key)
    setSession(null)
    setUser(null)
    setError('')
    setChecking(false)
  }, [])

  useEffect(() => {
    if (!session) return
    const abort = new AbortController()
    const timer = window.setTimeout(signOut, Math.max(0, session.expires - Date.now()))
    request<User>('/auth/me', { signal: abort.signal }, session.token)
      .then(profile => { setUser(profile); setError('') })
      .catch(err => {
        if (abort.signal.aborted) return
        if (err instanceof ApiError && err.status === 401) signOut()
        else setError(err.message)
      })
      .finally(() => { if (!abort.signal.aborted) setChecking(false) })
    return () => { abort.abort(); window.clearTimeout(timer) }
  }, [session, signOut, attempt])

  async function signIn(email: string, password: string) {
    const token = await request<Token>('/auth/login', {
      method: 'POST', body: JSON.stringify({ email, password }),
    })
    const profile = await request<User>('/auth/me', {}, token.access_token)
    const next = { token: token.access_token, expires: Date.now() + token.expires_in * 1000 }
    sessionStorage.setItem(key, JSON.stringify(next))
    setSession(next)
    setUser(profile)
    setError('')
    return profile
  }

  const call = useCallback(async <T,>(path: string, options?: RequestInit) => {
    try {
      return await request<T>(path, options, session?.token)
    } catch (err) {
      if (!options?.signal?.aborted && session && err instanceof ApiError && err.status === 401) signOut()
      throw err
    }
  }, [session, signOut])

  return <Session.Provider value={{
    user, checking, error, signIn, signOut, call,
    retry: () => { setChecking(true); setAttempt(value => value + 1) },
  }}>{children}</Session.Provider>
}

export function useSession() {
  const session = useContext(Session)
  if (!session) throw new Error('SessionProvider is required')
  return session
}

export function useResource<T>(path: string) {
  const { call } = useSession()
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>()
  const [version, setVersion] = useState(0)
  useEffect(() => {
    const abort = new AbortController()
    call<T>(path, { signal: abort.signal })
      .then(data => { if (!abort.signal.aborted) setResult({ path, data }) })
      .catch(error => { if (!abort.signal.aborted) setResult({ path, error: error.message }) })
    return () => abort.abort()
  }, [call, path, version])
  return {
    data: result?.path === path ? result.data : undefined,
    error: result?.path === path ? result.error : undefined,
    loading: result?.path !== path,
    reload: () => { setResult(undefined); setVersion(value => value + 1) },
  }
}
