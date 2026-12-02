import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { ApiError, request, type Token, type User } from '../lib/api'

const key = 'servicehub.session'
type StoredSession = { token: string; expires: number; refreshToken?: string }
function restore(): StoredSession | null {
  try {
    const stored = JSON.parse(sessionStorage.getItem(key) || 'null')
    if (typeof stored?.token === 'string' && typeof stored.expires === 'number' &&
      (stored.expires > Date.now() || typeof stored.refreshToken === 'string')) return stored
  } catch {
    // A malformed browser session can be discarded.
  }
  sessionStorage.removeItem(key)
  return null
}

function toSession(token: Token): StoredSession {
  return {
    token: token.access_token,
    expires: Date.now() + token.expires_in * 1000,
    refreshToken: token.refresh_token,
  }
}

function revoke(refreshToken?: string) {
  if (!refreshToken) return Promise.resolve()
  return request<void>('/auth/logout', {
    method: 'POST', body: JSON.stringify({ refresh_token: refreshToken }), keepalive: true,
  })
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
  const [initialSession] = useState(restore)
  const session = useRef(initialSession)
  const generation = useRef(0)
  const pending = useRef<Promise<StoredSession> | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [checking, setChecking] = useState(Boolean(initialSession))
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const clearSession = useCallback(() => {
    generation.current++
    pending.current = null
    session.current = null
    sessionStorage.removeItem(key)
    setUser(null)
    setError('')
    setChecking(false)
  }, [])

  const signOut = useCallback(() => {
    const refreshToken = session.current?.refreshToken
    const refreshing = pending.current
    clearSession()
    void (refreshing ?? Promise.resolve(null))
      .catch(() => null)
      .then(next => revoke(next?.refreshToken ?? refreshToken))
      .catch(() => { /* Local sign-out still succeeds if the server is unreachable. */ })
  }, [clearSession])

  const renew = useCallback((previous: StoredSession) => {
    if (pending.current) return pending.current
    const currentGeneration = generation.current
    const refreshing = request<Token>('/auth/refresh', {
      method: 'POST', body: JSON.stringify({ refresh_token: previous.refreshToken }),
    }).then(token => {
      const next = toSession(token)
      if (generation.current === currentGeneration) {
        session.current = next
        sessionStorage.setItem(key, JSON.stringify(next))
      }
      return next
    }).catch(err => {
      if (generation.current === currentGeneration && err instanceof ApiError && err.status === 401) clearSession()
      throw err
    }).finally(() => {
      if (pending.current === refreshing) pending.current = null
    })
    pending.current = refreshing
    return refreshing
  }, [clearSession])

  const call = useCallback(async <T,>(path: string, options?: RequestInit) => {
    const previous = session.current
    if (!previous) return request<T>(path, options)
    const currentGeneration = generation.current

    if (previous.expires > Date.now() || !previous.refreshToken) {
      try {
        return await request<T>(path, options, previous.token)
      } catch (err) {
        if (options?.signal?.aborted || currentGeneration !== generation.current ||
          !(err instanceof ApiError) || err.status !== 401) throw err
        if (!previous.refreshToken) {
          clearSession()
          throw err
        }
      }
    }

    options?.signal?.throwIfAborted()
    const next = session.current !== previous ? session.current : await renew(previous)
    options?.signal?.throwIfAborted()
    if (!next || generation.current !== currentGeneration) throw new ApiError(401, 'Session ended.')
    return request<T>(path, options, next.token)
  }, [clearSession, renew])

  useEffect(() => {
    if (!session.current) return
    const abort = new AbortController()
    const currentGeneration = generation.current
    call<User>('/auth/me', { signal: abort.signal })
      .then(profile => {
        if (!abort.signal.aborted && generation.current === currentGeneration) {
          setUser(profile)
          setError('')
        }
      })
      .catch(err => {
        if (abort.signal.aborted || generation.current !== currentGeneration) return
        if (err instanceof ApiError && err.status === 401) clearSession()
        else setError(err.message)
      })
      .finally(() => {
        if (!abort.signal.aborted && generation.current === currentGeneration) setChecking(false)
      })
    return () => abort.abort()
  }, [call, clearSession, attempt])

  async function signIn(email: string, password: string) {
    const token = await request<Token>('/auth/login', {
      method: 'POST', body: JSON.stringify({ email, password }),
    })
    const profile = await request<User>('/auth/me', {}, token.access_token)
    const next = toSession(token)
    generation.current++
    pending.current = null
    sessionStorage.setItem(key, JSON.stringify(next))
    session.current = next
    setUser(profile)
    setError('')
    setChecking(false)
    return profile
  }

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
