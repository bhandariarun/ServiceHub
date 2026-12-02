import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { money, query, type Page, type Service } from '../lib/api'
import { useResource } from '../lib/useResource'
import { Empty, Feedback, Header, Pager } from './ui'

export function ServiceList() {
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [category, setCategory] = useState('')
  const [sort, setSort] = useState('name')
  const [page, setPage] = useState(1)
  const categories = useResource<string[]>('/services/categories')
  const services = useResource<Page<Service>>('/services' + query({ q: term, category, sort, page }))
  const sharedError = Boolean(services.error && categories.error === services.error)

  function retryServices() {
    if (sharedError) categories.reload()
    services.reload()
  }

  function searchServices(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setTerm(search.trim())
    setPage(1)
  }

  return <>
    <Header eyebrow="Service catalog" title="Find a service" description="Browse services, choose a time, and request a booking." />
    <form className="panel filters" onSubmit={searchServices}>
      <label>Search services<input type="search" placeholder="e.g. plumbing" maxLength={120}
        value={search} onChange={event => setSearch(event.target.value)} /></label>
      <label>Category<select value={category} onChange={event => { setCategory(event.target.value); setPage(1) }}>
        <option value="">All categories</option>
        {categories.data?.map(item => <option key={item}>{item}</option>)}
      </select></label>
      <label>Sort by<select value={sort} onChange={event => { setSort(event.target.value); setPage(1) }}>
        <option value="name">Name</option><option value="price_asc">Lowest price</option>
        <option value="price_desc">Highest price</option><option value="newest">Newest</option>
      </select></label>
      <button>Search</button>
    </form>
    {!sharedError && <Feedback loading={false} error={categories.error} retry={categories.reload} />}
    <Feedback loading={services.loading} error={services.error} retry={retryServices} />
    {services.data && <>
      <p className="muted result-count">{services.data.total} {services.data.total === 1 ? 'service' : 'services'}</p>
      {!services.data.items.length && <Empty title="No services found" description="Try another search or category." />}
      <div className="cards">{services.data.items.map(service => <article className="panel service-card" key={service.id}>
        <span className="badge category">{service.category}</span><h2>{service.name}</h2><p>{service.description}</p>
        <div className="card-footer"><strong>{money(service.price)}</strong>
          <Link className="secondary" to={`/services/${service.id}`} aria-label={`View ${service.name}`}>View service</Link></div>
      </article>)}</div>
      <Pager data={services.data} setPage={setPage} />
    </>}
  </>
}
