import { useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router'

import { PhoneLink } from '../../components/actions'
import { ExpenseBreakdown, Route, rideBadge, When } from '../../components/rides'
import { Badge, Button, ButtonLink, Loaded, PageHeader, SectionTitle, Select } from '../../components/ui'
import { useToast } from '../../hooks/useToast'
import { money, plural } from '../../lib/format'
import { api } from '../../services/api'
import { useAction, useRide } from '../../services/queries'
import type { Booking, Ride } from '../../types/api'

function RequestPanel({ ride }: { ride: Ride }) {
  const [params] = useSearchParams()
  const options = Object.keys(ride.quotes).map(Number)
  const wanted = Number(params.get('seats') ?? 1)
  const [seats, setSeats] = useState(options.includes(wanted) ? wanted : 1)
  const toast = useToast()
  const navigate = useNavigate()
  const request = useAction(() => api<Booking>('/bookings', 'POST', { ride_id: ride.id, seats }))

  if (ride.my_booking && ['pending', 'accepted'].includes(ride.my_booking.status)) {
    return (
      <div className="panel p-5">
        <Badge status={ride.my_booking.status} />
        <p className="mt-2">
          You have {plural(ride.my_booking.seats, 'seat')}{' '}
          {ride.my_booking.status === 'pending' ? 'requested' : 'confirmed'} on this ride.
        </p>
        <ButtonLink to={`/passenger/bookings/${ride.my_booking.id}`} className="mt-4 w-full">
          View booking
        </ButtonLink>
      </div>
    )
  }
  if (ride.status !== 'scheduled' || ride.departed || options.length === 0) {
    return <p className="panel text-muted p-5">This ride is not taking new requests.</p>
  }
  return (
    <form
      className="panel space-y-4 p-5"
      onSubmit={(event) => {
        event.preventDefault()
        request.mutate(undefined, {
          onSuccess: (booking) => navigate(`/passenger/bookings/${booking.id}`, { state: { sent: true } }),
          onError: toast.error,
        })
      }}
    >
      <Select label="Seats needed" value={seats} onChange={(e) => setSeats(Number(e.target.value))}>
        {options.map((count) => (
          <option key={count} value={count}>
            {count}
          </option>
        ))}
      </Select>
      <div className="flex items-baseline justify-between">
        <span className="text-muted">Your estimated share</span>
        <span className="tnum font-display text-3xl font-bold">{money(ride.quotes[String(seats)])}</span>
      </div>
      <Button type="submit" className="w-full" busy={request.isPending}>
        Request {plural(seats, 'seat')}
      </Button>
      <p className="text-muted text-sm">
        No seat is held until the driver accepts. The share can change if others join or leave.
      </p>
    </form>
  )
}

export function PassengerRideDetails() {
  const { id = '' } = useParams()
  const query = useRide(id)
  return (
    <>
      <PageHeader title="Ride details" />
      <Loaded query={query}>
        {(ride) => (
          <div className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
            <div className="space-y-6">
              <section className="panel p-5 sm:p-6">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <When ride={ride} large />
                  <Badge status={rideBadge(ride)} />
                </div>
                <div className="mt-4">
                  <Route from={ride.departure} to={ride.destination} large />
                </div>
                <dl className="border-line mt-5 grid gap-4 border-t pt-4 sm:grid-cols-2">
                  <div>
                    <dt className="text-muted text-sm">Driver</dt>
                    <dd className="font-bold">{ride.driver.full_name}</dd>
                    <dd>
                      {ride.driver.phone ? (
                        <PhoneLink phone={ride.driver.phone} />
                      ) : (
                        <span className="text-muted text-sm">Number shown once confirmed</span>
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted text-sm">Car</dt>
                    <dd className="font-bold">{ride.vehicle.display_name}</dd>
                    <dd className="text-muted">{ride.vehicle.registration_number}</dd>
                  </div>
                  <div>
                    <dt className="text-muted text-sm">Seats</dt>
                    <dd className="font-bold">
                      {ride.available_seats} of {ride.seats_offered} free
                    </dd>
                  </div>
                </dl>
                {ride.notes && (
                  <p className="bg-paper mt-4 rounded-md p-3">
                    <span className="font-semibold">Driver’s note: </span>
                    {ride.notes}
                  </p>
                )}
              </section>
              <section>
                <SectionTitle>Fuel split as it stands</SectionTitle>
                <div className="panel px-4 py-2">
                  <ExpenseBreakdown expense={ride.expense} />
                </div>
              </section>
            </div>
            <div>
              <SectionTitle>Request a seat</SectionTitle>
              <RequestPanel key={ride.id} ride={ride} />
            </div>
          </div>
        )}
      </Loaded>
    </>
  )
}
