export type Role = 'CUSTOMER' | 'ADMIN'
export type Status = 'PENDING' | 'CONFIRMED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED'
export type User = { id: number; name: string; email: string; role: Role }
export type Service = {
  id: number; name: string; description: string; category: string; price: string; active: boolean
}
export type Booking = {
  id: number; scheduled_at: string; details: string; price: string; status: Status
  service: Service; customer: User
}
export type Page<T> = { items: T[]; total: number; page: number; page_size: number }
export type Token = { access_token: string; expires_in: number; refresh_token: string }

const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

export async function request<T>(
  path: string, options: RequestInit = {}, token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let response: Response
  try {
    response = await fetch(`${base}/api${path}`, { ...options, headers })
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new Error('Could not reach ServiceHub. Try again.')
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map(entry => {
          const field = entry.loc?.slice(1).join('.').replaceAll('_', ' ')
          return field ? `${field}: ${entry.msg}` : entry.msg
        }).join(' · ')
      : typeof detail === 'string' ? detail : 'The request failed. Try again.'
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? undefined as T : response.json()
}

export function query(values: Record<string, string | number>) {
  const params = new URLSearchParams()
  Object.entries(values).forEach(([key, value]) => {
    if (value !== '') params.set(key, String(value))
  })
  return `?${params}`
}

export const money = (price: string) =>
  new Intl.NumberFormat(undefined, { style: 'currency', currency: 'USD' }).format(Number(price))

export const dateTime = (date: string) =>
  new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(date))

export const statusLabels: Record<Status, string> = {
  PENDING: 'Pending', CONFIRMED: 'Confirmed', IN_PROGRESS: 'In progress',
  COMPLETED: 'Completed', CANCELLED: 'Cancelled',
}

export const transitions: Record<Status, Status[]> = {
  PENDING: ['CONFIRMED', 'CANCELLED'], CONFIRMED: ['IN_PROGRESS', 'CANCELLED'],
  IN_PROGRESS: ['COMPLETED'], COMPLETED: [], CANCELLED: [],
}
