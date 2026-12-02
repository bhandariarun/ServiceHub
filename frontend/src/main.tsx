import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Navigate, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { useState, type FormEvent } from 'react'
import { request, type Role, type User } from './api'
import { SessionProvider, useSession } from './session'
import { ErrorMessage, Feedback } from './ui'
import { Catalog, ServiceDetails, ServiceManager } from './services'
import { BookingDetails, BookingForm, Bookings, Dashboard } from './bookings'
import './style.css'

function Layout() {
  const { user, signOut } = useSession()
  const admin = user?.role === 'ADMIN'
  return <>
    <header className="top"><div className="shell top-inner">
      <Link className="brand" to={user ? '/dashboard' : '/services'}><span className="mark" aria-hidden="true">S</span> ServiceHub</Link>
      <nav aria-label="Main navigation">
        {user && <NavLink to="/dashboard">Dashboard</NavLink>}
        {admin ? <>
          <NavLink to="/admin/services">Services</NavLink><NavLink to="/admin/bookings">Bookings</NavLink>
        </> : <>
          <NavLink to="/services">Browse services</NavLink>
          {user && <NavLink to="/bookings">My bookings</NavLink>}
        </>}
      </nav>
      <div className="account">
        {user ? <><span>{user.name}</span><button className="secondary" onClick={signOut}>Sign out</button></>
          : <Link className="secondary" to="/login">Sign in</Link>}
      </div>
    </div></header>
    <main className="shell content"><Outlet /></main>
  </>
}

function Protected({ role }: { role?: Role }) {
  const { user, checking, error, retry } = useSession()
  const location = useLocation()
  if (checking || error) return <Feedback loading={checking} error={error} retry={retry} />
  if (!user) return <Navigate to="/login" state={{ next: location.pathname }} replace />
  if (role && user.role !== role) return <Navigate to="/dashboard" replace />
  return <Outlet />
}

function AuthForm({ register }: { register: boolean }) {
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

function App() {
  return <Routes><Route element={<Layout />}>
    <Route index element={<Navigate to="/services" replace />} />
    <Route path="services" element={<Catalog />} />
    <Route path="services/:id" element={<ServiceDetails />} />
    <Route path="login" element={<AuthForm key="login" register={false} />} />
    <Route path="register" element={<AuthForm key="register" register />} />
    <Route element={<Protected />}>
      <Route path="dashboard" element={<Dashboard />} />
    </Route>
    <Route element={<Protected role="CUSTOMER" />}>
      <Route path="services/:id/book" element={<BookingForm />} />
      <Route path="bookings" element={<Bookings />} />
      <Route path="bookings/:id" element={<BookingDetails />} />
    </Route>
    <Route element={<Protected role="ADMIN" />}>
      <Route path="admin/services" element={<ServiceManager />} />
      <Route path="admin/bookings" element={<Bookings admin />} />
      <Route path="admin/bookings/:id" element={<BookingDetails admin />} />
    </Route>
    <Route path="*" element={<section className="panel"><h1>Page not found</h1><Link to="/services">Browse services</Link></section>} />
  </Route></Routes>
}

createRoot(document.getElementById('root')!).render(
  <BrowserRouter><SessionProvider><App /></SessionProvider></BrowserRouter>,
)
