import { useState, type FormEvent } from 'react'
import { useSession } from '../context/AuthContext'
import { money, query, type Page, type Service } from '../lib/api'
import { useResource } from '../lib/useResource'
import { Empty, ErrorMessage, Feedback, Header, Pager } from './ui'

function ServiceEditor({ service, done, close }: { service: Service | null; done: () => void; close: () => void }) {
  const { call } = useSession()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const body = {
      name: String(fields.get('name')).trim(), category: String(fields.get('category')).trim(),
      description: String(fields.get('description')).trim(), price: String(fields.get('price')),
      active: fields.has('active'),
    }
    setBusy(true)
    setError('')
    try {
      await call<Service>(service ? `/services/${service.id}` : '/services', {
        method: service ? 'PUT' : 'POST', body: JSON.stringify(body),
      })
      done()
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }

  return <section className="panel detail">
    <h2>{service ? 'Edit service' : 'Add a service'}</h2>
    <form className="grid gap-3.5" onSubmit={save}>
      <div className="field-grid">
        <label>Name<input name="name" defaultValue={service?.name} required maxLength={120} /></label>
        <label>Category<input name="category" defaultValue={service?.category} required maxLength={80} /></label>
      </div>
      <label>Description<textarea name="description" defaultValue={service?.description} required maxLength={2000} rows={3} /></label>
      <label>Price (USD)<input name="price" type="number" required min="0" max="99999999.99" step="0.01" defaultValue={service?.price} /></label>
      <label className="check"><input name="active" type="checkbox" defaultChecked={service?.active ?? true} /> Available to customers</label>
      <ErrorMessage message={error} />
      <div className="actions"><button disabled={busy}>{busy ? 'Saving…' : 'Save service'}</button>
        <button type="button" className="secondary" disabled={busy} onClick={close}>Cancel</button></div>
    </form>
  </section>
}

export function ServiceManager() {
  const { call } = useSession()
  const [editor, setEditor] = useState<Service | null | undefined>()
  const [page, setPage] = useState(1)
  const [active, setActive] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const services = useResource<Page<Service>>('/admin/services' + query({ page, active }))
  async function deactivate(service: Service) {
    if (!window.confirm(`Deactivate ${service.name}?`)) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await call<void>(`/services/${service.id}`, { method: 'DELETE' })
      setNotice('Service deactivated.')
      if (active === 'true' && services.data?.items.length === 1 && page > 1) setPage(page - 1)
      services.reload()
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <Header eyebrow="Administration" title="Manage services" description="Set prices, update details and control which services customers can book."
      action={<button onClick={() => { setEditor(null); setNotice('') }}>Add service</button>} />
    {editor !== undefined && <ServiceEditor key={editor?.id ?? 'new'} service={editor} close={() => setEditor(undefined)}
      done={() => { setEditor(undefined); setNotice('Service saved.'); setPage(1); services.reload() }} />}
    {notice && <p role="status" className="notice">{notice}</p>}
    <ErrorMessage message={error} />
    <div className="panel filters"><label>Availability<select value={active} onChange={event => { setActive(event.target.value); setPage(1) }}>
      <option value="">All services</option><option value="true">Active</option><option value="false">Inactive</option>
    </select></label></div>
    <Feedback loading={services.loading} error={services.error} retry={services.reload} />
    {services.data && <>
      {!services.data.items.length ? <Empty title="No services found" description="Add a service or change the availability filter." />
        : <div className="panel table-wrap"><table><thead><tr><th>Service</th><th>Price</th><th>Availability</th><th>Actions</th></tr></thead>
          <tbody>{services.data.items.map(service => <tr key={service.id}>
            <td><strong>{service.name}</strong><small>{service.category}</small></td><td>{money(service.price)}</td>
            <td><span className={`badge ${service.active ? 'status-confirmed' : 'status-cancelled'}`}>{service.active ? 'Active' : 'Inactive'}</span></td>
            <td><div className="actions"><button className="secondary" disabled={busy} onClick={() => { setEditor(service); setNotice(''); window.scrollTo(0, 0) }}>
              Edit<span className="sr-only"> {service.name}</span></button>
              {service.active && <button className="secondary" disabled={busy} onClick={() => void deactivate(service)}>
                Deactivate<span className="sr-only"> {service.name}</span></button>}</div></td>
          </tr>)}</tbody></table></div>}
      <Pager data={services.data} setPage={setPage} />
    </>}
  </>
}
