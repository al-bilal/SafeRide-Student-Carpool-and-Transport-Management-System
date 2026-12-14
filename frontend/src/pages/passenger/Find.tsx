import { ChevronLeft, ChevronRight, SearchX } from 'lucide-react'
import { useSearchParams } from 'react-router'

import { RideRow } from '../../components/rides'
import { Badge, Button, ButtonLink, EmptyState, Loaded, PageHeader, Select } from '../../components/ui'
import { money, plural } from '../../lib/format'
import { query } from '../../services/api'
import { useSearch } from '../../services/queries'
import type { Ride } from '../../types/api'
import { SearchForm } from './SearchForm'

export function FindRides() {
  return (
    <>
      <PageHeader
        title="Find a ride"
        description="Partial names work: “johar” finds Johar Town. Leave a box empty to include everything."
      />
      <div className="panel max-w-2xl p-5 sm:p-6">
        <SearchForm />
      </div>
    </>
  )
}

function Result({ ride, seats }: { ride: Ride; seats: number }) {
  const booked = ride.my_booking?.status === 'accepted' || ride.my_booking?.status === 'pending'
  const mine = booked ? ride.my_booking : null
  const price = mine ? mine.expense_share : ride.quotes[String(seats)]
  return (
    <RideRow
      ride={ride}
      to={`/passenger/rides/${ride.id}?seats=${seats}`}
      meta={<span className="text-muted text-sm">{ride.driver.full_name}, {ride.vehicle.display_name}</span>}
      badge={ride.my_booking ? <Badge status={ride.my_booking.status} /> : <span />}
      aside={
        price && (
          <p className="text-right">
            <span className="tnum font-display block text-xl font-bold">{money(price)}</span>
            <span className="text-muted text-sm">
              {mine ? 'your share, ' : 'est. for '}
              {plural(mine ? mine.seats : seats, 'seat')}
            </span>
          </p>
        )
      }
    />
  )
}

export function SearchResults() {
  const [params, setParams] = useSearchParams()
  const criteria = {
    departure: params.get('departure') ?? '',
    destination: params.get('destination') ?? '',
    travel_date: params.get('travel_date') ?? '',
    seats: params.get('seats') ?? '1',
  }
  const sort = params.get('sort') ?? 'departure'
  const page = Number(params.get('page') ?? '1')
  const results = useSearch(query({ ...criteria, sort, page }))

  const update = (changes: Record<string, string>) =>
    setParams((current) => {
      const next = new URLSearchParams(current)
      Object.entries(changes).forEach(([key, value]) => next.set(key, value))
      return next
    })

  return (
    <>
      <PageHeader title="Search results" />
      <details className="panel mb-5 p-4">
        <summary className="font-semibold">
          {criteria.departure || 'Anywhere'} to {criteria.destination || 'anywhere'},{' '}
          {criteria.travel_date || 'any date'}, {plural(Number(criteria.seats), 'seat')}
          <span className="text-teal ml-2">Change</span>
        </summary>
        <div className="mt-4">
          <SearchForm key={params.toString()} initial={criteria} />
        </div>
      </details>
      <Loaded query={results}>
        {(data) =>
          data.total === 0 ? (
            <EmptyState
              icon={SearchX}
              title="No rides match your search"
              action={<ButtonLink to="/passenger/results">Show all open rides</ButtonLink>}
            >
              Try another date, a shorter place name or fewer seats.
            </EmptyState>
          ) : (
            <>
              <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
                <p className="font-semibold">{plural(data.total, 'ride')} found</p>
                <div className="w-52">
                  <Select
                    label="Sort by"
                    value={sort}
                    onChange={(event) => update({ sort: event.target.value, page: '1' })}
                  >
                    <option value="departure">Departure time</option>
                    <option value="cost">Lowest share</option>
                  </Select>
                </div>
              </div>
              <ul className="space-y-3">
                {data.items.map((ride) => (
                  <Result key={ride.id} ride={ride} seats={Number(criteria.seats)} />
                ))}
              </ul>
              {data.pages > 1 && (
                <nav aria-label="Pages" className="mt-6 flex items-center justify-center gap-4">
                  <Button variant="secondary" small disabled={data.page === 1} onClick={() => update({ page: String(data.page - 1) })}>
                    <ChevronLeft className="size-4" aria-hidden /> Previous
                  </Button>
                  <span className="tnum">
                    Page {data.page} of {data.pages}
                  </span>
                  <Button variant="secondary" small disabled={data.page === data.pages} onClick={() => update({ page: String(data.page + 1) })}>
                    Next <ChevronRight className="size-4" aria-hidden />
                  </Button>
                </nav>
              )}
            </>
          )
        }
      </Loaded>
    </>
  )
}
