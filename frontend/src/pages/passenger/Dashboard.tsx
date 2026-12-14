import { ArrowRight, Search, Ticket } from 'lucide-react'
import { Link } from 'react-router'

import { PhoneLink } from '../../components/actions'
import { ActivityFeed } from '../../components/ActivityFeed'
import { Route, When } from '../../components/rides'
import { Badge, ButtonLink, EmptyState, Figures, Loaded, PageHeader, SectionTitle } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { dayLabel, money, timeLabel } from '../../lib/format'
import { useDashboard } from '../../services/queries'
import type { Dashboard } from '../../types/api'
import { SearchForm } from './SearchForm'

function Board({ data }: { data: Dashboard }) {
  const { counts, money: totals } = data
  const next = data.upcoming[0]
  return (
    <div className="space-y-8">
      <section className="panel p-5" aria-label="Search rides">
        <SearchForm compact />
        <p className="text-muted mt-3 text-sm">
          {counts.available_rides} rides are open for requests right now.
        </p>
      </section>

      <div className="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
        <div className="space-y-8">
          <section>
            <SectionTitle>Your next journey</SectionTitle>
            {next ? (
              <article className="panel border-t-teal overflow-hidden border-t-4">
                <div className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <When ride={next.ride} large />
                    <Badge status={next.status} />
                  </div>
                  <div className="mt-4">
                    <Route from={next.ride.departure} to={next.ride.destination} large />
                  </div>
                </div>
                <div className="border-line-strong flex flex-wrap items-center justify-between gap-3 border-t border-dashed p-5">
                  <div>
                    <p className="font-bold">{next.driver.full_name}</p>
                    <p className="text-muted text-sm">
                      {next.vehicle.display_name}, {next.vehicle.registration_number}
                    </p>
                    {next.driver.phone && <PhoneLink phone={next.driver.phone} />}
                  </div>
                  <div className="text-right">
                    <p className="text-muted text-sm">Your share</p>
                    <p className="tnum font-display text-2xl font-bold">{money(next.expense_share)}</p>
                  </div>
                </div>
              </article>
            ) : (
              <EmptyState
                icon={Ticket}
                title="No confirmed journey yet"
                action={<ButtonLink to="/passenger/find">Find a ride</ButtonLink>}
              >
                Once a driver accepts your request, the trip appears here.
              </EmptyState>
            )}
          </section>

          {data.pending.length > 0 && (
            <section>
              <SectionTitle>Waiting for drivers</SectionTitle>
              <ul className="panel divide-line divide-y">
                {data.pending.map((booking) => (
                  <li key={booking.id}>
                    <Link
                      to={`/passenger/bookings/${booking.id}`}
                      className="hover:bg-paper flex items-center justify-between gap-3 p-4"
                    >
                      <span>
                        <span className="block font-semibold">
                          {booking.ride.departure} to {booking.ride.destination}
                        </span>
                        <span className="text-muted text-sm">
                          {dayLabel(booking.ride.travel_date)} at {timeLabel(booking.ride.departure_time)}, with{' '}
                          {booking.driver.full_name}
                        </span>
                      </span>
                      <ArrowRight className="text-teal size-5 shrink-0" aria-hidden />
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <div className="space-y-8">
          <section>
            <SectionTitle
              action={
                <Link to="/passenger/expenses" className="text-teal font-semibold">
                  Details
                </Link>
              }
            >
              Estimated expenses
            </SectionTitle>
            <dl className="panel tnum divide-line divide-y px-4">
              <div className="flex justify-between py-2.5">
                <dt className="text-muted">Upcoming trips</dt>
                <dd className="font-bold">{money(totals.upcoming_expense)}</dd>
              </div>
              <div className="flex justify-between py-2.5">
                <dt className="text-muted">Completed trips</dt>
                <dd className="font-bold">{money(totals.completed_expense)}</dd>
              </div>
            </dl>
          </section>
          <section>
            <SectionTitle>Recent activity</SectionTitle>
            <ActivityFeed items={data.recent_activity} />
          </section>
        </div>
      </div>

      <Figures
        items={[
          { label: 'Total bookings', value: counts.total_bookings },
          { label: 'Pending', value: counts.pending_requests },
          { label: 'Accepted', value: counts.accepted_bookings },
          { label: 'Upcoming journeys', value: counts.upcoming_journeys },
          { label: 'Completed journeys', value: counts.completed_journeys },
        ]}
      />
    </div>
  )
}

export function PassengerDashboard() {
  const { user } = useAuth()
  const query = useDashboard()
  return (
    <>
      <PageHeader
        title={`Where to, ${user?.full_name.split(' ')[0]}?`}
        actions={
          <ButtonLink to="/passenger/results" variant="secondary">
            <Search className="size-4" aria-hidden /> Browse all rides
          </ButtonLink>
        }
      />
      <Loaded query={query}>{(data) => <Board data={data} />}</Loaded>
    </>
  )
}
