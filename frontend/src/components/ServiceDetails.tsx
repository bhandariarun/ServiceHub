import { Link, useParams } from 'react-router-dom'
import { useSession } from '../context/AuthContext'
import { money, type Service } from '../lib/api'
import { useResource } from '../lib/useResource'
import { Feedback, Header } from './ui'

export function ServiceDetails() {
  const { id } = useParams()
  const { user } = useSession()
  const service = useResource<Service>(`/services/${id}`)
  return <>
    <Link className="back" to="/services">Back to services</Link>
    <Feedback loading={service.loading} error={service.error} retry={service.reload} />
    {service.data && <>
      <Header eyebrow={service.data.category} title={service.data.name} description={service.data.description} />
      <section className="panel detail"><h2>Booking price</h2><p className="price">{money(service.data.price)}</p>
        {user?.role !== 'ADMIN' && <Link className="button" to={`/services/${id}/book`}>Request booking</Link>}
      </section>
    </>}
  </>
}
