import type { ReactNode } from 'react'
import { statusLabels, type Page, type Status } from '../lib/api'

export function Header({ eyebrow, title, description, action }: {
  eyebrow: string; title: string; description: string; action?: ReactNode
}) {
  return <header className="page-header">
    <div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p>{description}</p></div>
    {action}
  </header>
}

export function ErrorMessage({ message }: { message?: string }) {
  return message ? <p role="alert" className="error">{message}</p> : null
}

export function Feedback({ loading, error, retry }: {
  loading: boolean; error?: string; retry?: () => void
}) {
  if (loading) return <p className="panel muted" role="status">Loading…</p>
  if (!error) return null
  return <div className="panel"><ErrorMessage message={error} />
    {retry && <button className="secondary" onClick={retry}>Try again</button>}</div>
}

export function Empty({ title, description }: { title: string; description: string }) {
  return <div className="panel empty"><h2>{title}</h2><p>{description}</p></div>
}

export function Pager({ data, setPage }: { data: Page<unknown>; setPage: (page: number) => void }) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size))
  if (pages === 1 && data.page === 1) return null
  return <nav className="pagination" aria-label="Pagination">
    <button className="secondary" disabled={data.page <= 1} onClick={() => setPage(data.page - 1)}>Previous</button>
    <span>Page {data.page} of {pages}</span>
    <button className="secondary" disabled={data.page >= pages} onClick={() => setPage(data.page + 1)}>Next</button>
  </nav>
}

export function StatusBadge({ status }: { status: Status }) {
  return <span className={`badge status-${status.toLowerCase()}`}>{statusLabels[status]}</span>
}
