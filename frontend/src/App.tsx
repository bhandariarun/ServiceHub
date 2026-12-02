import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { BookingDetails, BookingForm, Bookings, Dashboard } from './components/Bookings'
import { Login } from './components/Login'
import { ServiceDetails } from './components/ServiceDetails'
import { ServiceList } from './components/ServiceList'
import { ServiceManager } from './components/ServiceManager'
import { Feedback } from './components/ui'
import { useSession } from './context/AuthContext'
import type { Role } from './lib/api'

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

export function App() {
  return <Routes><Route element={<Layout />}>
    <Route index element={<Navigate to="/services" replace />} />
    <Route path="services" element={<ServiceList />} />
    <Route path="services/:id" element={<ServiceDetails />} />
    <Route path="login" element={<Login key="login" register={false} />} />
    <Route path="register" element={<Login key="register" register />} />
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
