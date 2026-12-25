import { CalendarPlus, Car, CheckCheck, PlusCircle } from 'lucide-react'
import { Link } from 'react-router'

import { PassengerLine } from '../../components/actions'
import { ActivityFeed } from '../../components/ActivityFeed'
import { Route, When } from '../../components/rides'
import { ButtonLink, EmptyState, Figures, Loaded, PageHeader, SectionTitle } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { dayLabel, money, plural, timeLabel } from '../../lib/format'
import { useDashboard } from '../../services/queries'
import type { Dashboard, Ride } from '../../types/api'

/** The next departure, with its seats drawn out so gaps are obvious at a glance. */
function NextDeparture({ ride }: { ride: Ride }) {
  return (
    <section aria-label="Next departure" className="bg-navy rounded-xl p-6 text-white sm:p-7">
      <p className="text-mint font-semibold">Next departure</p>
      <div className="mt-3 flex flex-col gap-5 sm:flex-row sm:items-start sm:gap-10">
        <div>
          <p className="tnum font-display text-4xl font-extrabold">{timeLabel(ride.departure_time)}</p>
          <p className="font-semibold text-white/70">{dayLabel(ride.travel_date)}</p>
        </div>
        <div className="min-w-0 flex-1">
          <Route from={ride.departure} to={ride.destination} large />
        </div>
      </div>
      <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-white/15 pt-4">
        <div>
          <div
            className="flex gap-1.5"
            role="img"
            aria-label={`${ride.booked_seats} of ${ride.seats_offered} seats confirmed`}
          >
            {Array.from({ length: ride.seats_offered }, (_, seat) => (
              <span
                key={seat}
                className={
                  seat < ride.booked_seats
                    ? 'bg-mint h-6 w-5 rounded-t-lg rounded-b-sm'
                    : 'h-6 w-5 rounded-t-lg rounded-b-sm border-2 border-white/35'
                }
              />
            ))}
          </div>
          <p className="mt-1.5 text-sm text-white/70">
            {ride.booked_seats} confirmed, {plural(ride.available_seats, 'seat')} free
          </p>
        </div>
        <ButtonLink to={`/driver/rides/${ride.id}`} variant="inverse">
          Open ride
        </ButtonLink>
      </div>
    </section>
  )
}

function Board({ data }: { data: Dashboard }) {
  const { counts, money: totals } = data
  return (
    <div className="space-y-8">
      {data.next_ride ? (
        <NextDeparture ride={data.next_ride} />
      ) : counts.vehicles === 0 ? (
        <EmptyState
          icon={Car}
          title="Start by adding your car"
          action={<ButtonLink to="/driver/vehicles/new">Add vehicle</ButtonLink>}
        >
          You need a registered vehicle before you can publish a ride.
        </EmptyState>
      ) : (
        <EmptyState
          icon={CalendarPlus}
          title="No upcoming rides"
          action={<ButtonLink to="/driver/rides/new">Publish a ride</ButtonLink>}
        >
          Publish your next commute so passengers can request a seat.
        </EmptyState>
      )}

      <Figures
        items={[
          { label: 'Published rides', value: counts.total_rides },
          { label: 'Upcoming', value: counts.upcoming_rides },
          { label: 'Completed', value: counts.completed_rides },
          { label: 'Free seats', value: counts.available_seats },
          { label: 'Confirmed riders', value: counts.confirmed_passengers },
        ]}
      />

      {data.needs_completion.length > 0 && (
        <section className="bg-amber-soft rounded-lg p-4">
          <h2 className="text-amber flex items-center gap-2 font-bold">
            <CheckCheck className="size-5" aria-hidden /> Mark finished rides as completed
          </h2>
          <ul className="mt-2 space-y-1">
            {data.needs_completion.map((ride) => (
              <li key={ride.id}>
                <Link to={`/driver/rides/${ride.id}`} className="font-semibold underline">
                  {ride.departure} to {ride.destination}, {dayLabel(ride.travel_date)}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
        <section>
          <SectionTitle
            action={
              <Link to="/driver/requests" className="text-teal font-semibold">
                All requests
              </Link>
            }
          >
            Waiting for your answer ({counts.pending_requests})
          </SectionTitle>
          {data.pending.length === 0 ? (
            <p className="panel text-muted p-5">No requests are waiting.</p>
          ) : (
            <ul className="panel divide-line divide-y">
              {data.pending.map((booking) => (
                <li key={booking.id} className="p-4">
                  <p className="mb-2 flex flex-wrap items-baseline gap-x-2 text-sm font-semibold">
                    <When ride={booking.ride} />
                    <span className="text-muted">
                      {booking.ride.departure} to {booking.ride.destination}
                    </span>
                  </p>
                  <PassengerLine line={booking} canReview />
                </li>
              ))}
            </ul>
          )}
        </section>

        <div className="space-y-8">
          <section>
            <SectionTitle
              action={
                <Link to="/driver/expenses" className="text-teal font-semibold">
                  Details
                </Link>
              }
            >
              Fuel estimates
            </SectionTitle>
            <dl className="panel tnum divide-line divide-y px-4">
              {[
                ['Fuel across your rides', totals.fuel_total],
                ['Covered by passengers', totals.recovered],
                ['Your share, upcoming', totals.own_share_upcoming],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between gap-3 py-2.5">
                  <dt className="text-muted">{label}</dt>
                  <dd className="font-bold">{money(value)}</dd>
                </div>
              ))}
            </dl>
          </section>
          <section>
            <SectionTitle>Recent activity</SectionTitle>
            <ActivityFeed items={data.recent_activity} />
          </section>
        </div>
      </div>
    </div>
  )
}

export function DriverDashboard() {
  const { user } = useAuth()
  const query = useDashboard()
  return (
    <>
      <PageHeader
        title={`Hello, ${user?.full_name.split(' ')[0]}`}
        description="Your rides, requests and fuel shares."
        actions={
          <ButtonLink to="/driver/rides/new">
            <PlusCircle className="size-4" aria-hidden /> Publish ride
          </ButtonLink>
        }
      />
      <Loaded query={query}>{(data) => <Board data={data} />}</Loaded>
    </>
  )
}
