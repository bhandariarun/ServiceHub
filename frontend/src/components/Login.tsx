import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useSession } from '../context/AuthContext'
import { request, type User } from '../lib/api'
import { ErrorMessage } from './ui'

export function Login({ register }: { register: boolean }) {
  const { user, signIn } = useSession()
  const navigate = useNavigate()
  const location = useLocation()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const next = typeof location.state?.next === 'string' && /^\/(?!\/)/.test(location.state.next)
    ? location.state.next : '/dashboard'
  if (user) return <Navigate to={user.role === 'ADMIN' ? '/dashboard' : next} replace />

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const email = String(fields.get('email')).trim()
    const password = String(fields.get('password'))
    const name = String(fields.get('name') || '').trim()
    setError('')
    setBusy(true)
    try {
      if (register) await request<User>('/auth/register', {
        method: 'POST', body: JSON.stringify({ name, email, password }),
      })
      const profile = await signIn(email, password)
      navigate(profile.role === 'ADMIN' ? '/dashboard' : next, { replace: true })
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }

  return <section className="auth panel">
    <p className="eyebrow">Your ServiceHub account</p>
    <h1>{register ? 'Create your account' : 'Sign in'}</h1>
    <p className="muted">{register ? 'Book services and keep track of upcoming appointments.' : 'Manage your bookings from one place.'}</p>
    <form className="grid gap-3.5" onSubmit={submit}>
      {register && <label>Full name<input name="name" autoComplete="name" required maxLength={100} pattern=".*\S.*" /></label>}
      <label>Email<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
      <label>Password<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'}
        required minLength={register ? 8 : 1} maxLength={128} /></label>
      {register && <small>Use at least 8 characters.</small>}
      <ErrorMessage message={error} />
      <button disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
    </form>
    <p className="muted">{register ? 'Already have an account?' : 'New to ServiceHub?'}{' '}
      <Link to={register ? '/login' : '/register'} state={location.state}>{register ? 'Sign in' : 'Create an account'}</Link>
    </p>
  </section>
}
