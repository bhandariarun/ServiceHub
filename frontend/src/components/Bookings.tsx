import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { dateTime, money, query, statusLabels, transitions, type Booking, type Page, type Service, type Status } from '../lib/api'
import { useSession } from '../context/AuthContext'
import { useResource } from '../lib/useResource'
import { Empty, ErrorMessage, Feedback, Header, Pager, StatusBadge } from './ui'

const bookingChartColors: Record<Status, string> = {
  PENDING: '#a96114',
  CONFIRMED: '#2167a0',
  IN_PROGRESS: '#7651a6',
  COMPLETED: '#087862',
  CANCELLED: '#a74352',
}

export function Dashboard() {
  const { user } = useSession()
  const admin = user?.role === 'ADMIN'
  const endpoint = admin ? '/admin/bookings' : '/bookings'
  const recent = useResource<Page<Booking>>(endpoint + query({ page_size: 5 }))
  const name = user?.name.split(/\s+/)[0]
  return <>
    <Header eyebrow={admin ? 'Administration' : 'Customer dashboard'} title={admin ? 'Admin dashboard' : `Welcome, ${name}`}
      description={admin ? 'Review incoming requests and keep the service catalog up to date.' : 'Review your recent requests or find a service to book.'} />
    <div className="dashboard-grid">
      <div className="panel"><h2>{admin ? 'Service catalog' : 'Find a service'}</h2>
        <p>{admin ? 'Manage prices and availability.' : 'See what you can book and compare prices.'}</p>
        <Link className="secondary" to={admin ? '/admin/services' : '/services'}>{admin ? 'Manage services' : 'Browse services'}</Link></div>
      <div className="panel"><h2>{admin ? 'All bookings' : 'My bookings'}</h2>
        <p>{recent.data ? `${recent.data.total} ${recent.data.total === 1 ? 'booking' : 'bookings'}` : 'View your booking list.'}</p>
        <Link className="secondary" to={endpoint}>View bookings</Link></div>
    </div>
    {admin && <BookingStatusChart />}
    <h2 className="section-title">Recent bookings</h2>
    <Feedback loading={recent.loading} error={recent.error} retry={recent.reload} />
    {recent.data && (recent.data.items.length ? <BookingTable items={recent.data.items} admin={admin} /> :
      <Empty title="No bookings yet" description={admin ? 'Customer requests will appear here.' : 'Your requests will appear here once you book a service.'} />)}
  </>
}

function BookingStatusChart() {
  const counts = useResource<Record<Status, number>>('/admin/bookings/status-counts')
  const data = counts.data
  const statuses = Object.keys(statusLabels) as Status[]
  const total = data ? statuses.reduce((sum, status) => sum + data[status], 0) : 0
  let cumulativeCount = 0
  const segments = total && data ? statuses.filter(status => data[status] > 0).map(status => {
    const start = cumulativeCount / total * 100
    cumulativeCount += data[status]
    return `${bookingChartColors[status]} ${start}% ${cumulativeCount / total * 100}%`
  }) : []

  return <section className="panel booking-chart" aria-labelledby="booking-chart-title">
    <h2 id="booking-chart-title">Bookings by status</h2>
    <Feedback loading={counts.loading} error={counts.error} retry={counts.reload} />
    {data && (total === 0 ? <p className="muted">No bookings to chart yet.</p> : <div className="booking-chart-layout">
      <div className="booking-chart-donut" style={{ background: `conic-gradient(${segments.join(', ')})` }}>
        <div className="booking-chart-total">
          <strong>{total.toLocaleString()}</strong>
          <span>{total === 1 ? 'Total booking' : 'Total bookings'}</span>
        </div>
      </div>
      <ul className="booking-chart-bars" role="list">
        {statuses.map(status => <li key={status}>
          <StatusBadge status={status} />
          <span className="booking-chart-track" aria-hidden="true">
            <span style={{ width: `${data[status] / total * 100}%`, backgroundColor: bookingChartColors[status] }} />
          </span>
          <strong>{data[status].toLocaleString()}</strong>
        </li>)}
      </ul>
    </div>)}
  </section>
}

export function BookingForm() {
  const { id } = useParams()
  const { call } = useSession()
  const navigate = useNavigate()
  const service = useResource<Service>(`/services/${id}`)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const when = new Date(String(fields.get('when')))
    const details = String(fields.get('details')).trim()
    if (!Number.isFinite(when.getTime()) || when.getTime() <= Date.now()) {
      setError('Choose a date and time in the future.')
      return
    }
    if (!details) { setError('Enter a few details for your booking.'); return }
    setError('')
    setBusy(true)
    try {
      const booking = await call<Booking>('/bookings', { method: 'POST', body: JSON.stringify({
        service_id: Number(id), scheduled_at: when.toISOString(), details,
      }) })
      navigate(`/bookings/${booking.id}`, { replace: true })
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <Link className="back" to={`/services/${id}`}>Back to service</Link>
    <Feedback loading={service.loading} error={service.error} retry={service.reload} />
    {service.data && <>
      <Header eyebrow="Booking request" title={service.data.name} description={`Booking price ${money(service.data.price)}`} />
      <form className="panel detail grid gap-3.5" onSubmit={submit}>
        <label>Date and time<input type="datetime-local" name="when" required /></label>
        <small>Times are entered in your device’s local time zone.</small>
        <label>Booking details<textarea name="details" required maxLength={2000} rows={5} placeholder="Anything we should know before the visit?" /></label>
        <ErrorMessage message={error} />
        <div><button disabled={busy}>{busy ? 'Sending…' : 'Submit booking'}</button></div>
      </form>
    </>}
  </>
}

function BookingTable({ items, admin }: { items: Booking[]; admin?: boolean }) {
  const endpoint = admin ? '/admin/bookings' : '/bookings'
  return <div className="panel table-wrap"><table><thead><tr>
    <th>Service</th>{admin && <th>Customer</th>}<th>Scheduled for</th><th>Status</th><th>Price</th>
  </tr></thead><tbody>{items.map(booking => <tr key={booking.id}>
    <td><Link to={`${endpoint}/${booking.id}`}>{booking.service.name}</Link><small>Booking #{booking.id}</small></td>
    {admin && <td>{booking.customer.name}<small>{booking.customer.email}</small></td>}
    <td>{dateTime(booking.scheduled_at)}</td><td><StatusBadge status={booking.status} /></td><td>{money(booking.price)}</td>
  </tr>)}</tbody></table></div>
}

export function Bookings({ admin }: { admin?: boolean }) {
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [sort, setSort] = useState('newest')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const bookings = useResource<Page<Booking>>((admin ? '/admin/bookings' : '/bookings') +
    query({ page, status, sort, date_from: dateFrom, date_to: dateTo }))
  return <>
    <Header eyebrow={admin ? 'Administration' : 'Customer dashboard'} title={admin ? 'Manage bookings' : 'My bookings'}
      description={admin ? 'Filter requests and open a booking to update its status.' : 'See your booking history and manage upcoming requests.'}
      action={!admin && <Link className="button" to="/services">Browse services</Link>} />
    <div className="panel filters">
      <label>Status<select value={status} onChange={event => { setStatus(event.target.value); setPage(1) }}>
        <option value="">All statuses</option>
        {Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
      </select></label>
      <label>From (UTC)<input type="date" value={dateFrom} onChange={event => { setDateFrom(event.target.value); setPage(1) }} /></label>
      <label>Through (UTC)<input type="date" value={dateTo} onChange={event => { setDateTo(event.target.value); setPage(1) }} /></label>
      <label>Sort by<select value={sort} onChange={event => { setSort(event.target.value); setPage(1) }}>
        <option value="newest">Newest request</option><option value="scheduled_asc">Earliest appointment</option>
        <option value="scheduled_desc">Latest appointment</option>
      </select></label>
    </div>
    <Feedback loading={bookings.loading} error={bookings.error} retry={bookings.reload} />
    {bookings.data && <>
      {bookings.data.items.length ? <BookingTable items={bookings.data.items} admin={admin} />
        : <Empty title="No bookings found" description="Matching bookings will appear here." />}
      <Pager data={bookings.data} setPage={setPage} />
    </>}
  </>
}

export function BookingDetails({ admin }: { admin?: boolean }) {
  const { id } = useParams()
  const { call } = useSession()
  const list = admin ? '/admin/bookings' : '/bookings'
  const path = `${list}/${id}`
  const booking = useResource<Booking>(path)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const data = booking.data

  async function update(status: Status) {
    if (status === 'CANCELLED' && !window.confirm('Cancel this booking?')) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (admin) await call<Booking>(path + '/status', { method: 'PATCH', body: JSON.stringify({ status }) })
      else await call<Booking>(path + '/cancel', { method: 'POST' })
      setNotice(status === 'CANCELLED' ? 'Booking cancelled.' : 'Booking status updated.')
      booking.reload()
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <Link className="back" to={list}>Back to bookings</Link>
    <Feedback loading={booking.loading} error={booking.error} retry={booking.reload} />
    {notice && <p role="status" className="notice">{notice}</p>}
    {data && <>
      <Header eyebrow={`Booking #${data.id}`} title={data.service.name} description={dateTime(data.scheduled_at)}
        action={<StatusBadge status={data.status} />} />
      <section className="panel detail">
        <h2>Booking details</h2>
        <dl><dt>Total</dt><dd>{money(data.price)}</dd>
          {admin && <><dt>Customer</dt><dd>{data.customer.name} · {data.customer.email}</dd></>}
          <dt>Notes</dt><dd className="notes">{data.details}</dd>
        </dl>
        <ErrorMessage message={error} />
        <div className="actions">
          {admin ? transitions[data.status].map(status => <button key={status} disabled={busy} onClick={() => void update(status)}>
            {status === 'CONFIRMED' ? 'Confirm booking' : status === 'IN_PROGRESS' ? 'Start work' :
              status === 'COMPLETED' ? 'Mark complete' : 'Cancel booking'}</button>)
            : transitions[data.status].includes('CANCELLED') && new Date(data.scheduled_at).getTime() > Date.now() &&
              <button className="secondary" disabled={busy} onClick={() => void update('CANCELLED')}>Cancel booking</button>}
        </div>
      </section>
    </>}
  </>
}
