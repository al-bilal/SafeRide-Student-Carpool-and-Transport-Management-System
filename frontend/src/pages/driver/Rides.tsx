import clsx from 'clsx'
import { CalendarClock, History, PlusCircle, Route as RouteIcon } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import { PassengerLine } from '../../components/actions'
import { ConfirmDialog } from '../../components/overlays'
import { ExpenseBreakdown, RideList, Route, rideBadge, When } from '../../components/rides'
import {
  Badge,
  Button,
  ButtonLink,
  EmptyState,
  Loaded,
  PageHeader,
  SectionTitle,
} from '../../components/ui'
import { useToast } from '../../hooks/useToast'
import { money, plural } from '../../lib/format'
import { api } from '../../services/api'
import { useAction, useMyRides, useRide } from '../../services/queries'
import type { Ride } from '../../types/api'

const rideLink = (ride: Ride) => `/driver/rides/${ride.id}`

const publish = (
  <ButtonLink to="/driver/rides/new">
    <PlusCircle className="size-4" aria-hidden /> Publish ride
  </ButtonLink>
)

const filters = [
  ['all', 'All'],
  ['scheduled', 'Scheduled'],
  ['completed', 'Completed'],
  ['cancelled', 'Cancelled'],
] as const

export function MyRides() {
  const rides = useMyRides()
  const [filter, setFilter] = useState<(typeof filters)[number][0]>('all')
  return (
    <>
      <PageHeader title="My rides" description="Everything you have published." actions={publish} />
      <div className="mb-4 flex flex-wrap gap-1" role="group" aria-label="Filter by status">
        {filters.map(([value, label]) => (
          <button
            key={value}
            aria-pressed={filter === value}
            onClick={() => setFilter(value)}
            className={clsx(
              'rounded-md px-3 py-1.5 font-semibold',
              filter === value ? 'bg-navy text-white' : 'text-muted hover:bg-line/60',
            )}
          >
            {label}
          </button>
        ))}
      </div>
      <Loaded query={rides}>
        {(list) => {
          const shown = list.filter((ride) => filter === 'all' || ride.status === filter)
          return shown.length ? (
            <RideList rides={shown} to={rideLink} />
          ) : (
            <EmptyState icon={RouteIcon} title="No rides here">
              {filter === 'all' ? 'Publish your first ride.' : 'No rides have this status.'}
            </EmptyState>
          )
        }}
      </Loaded>
    </>
  )
}

export function DriverUpcoming() {
  const rides = useMyRides('upcoming')
  return (
    <>
      <PageHeader title="Upcoming trips" description="Soonest first, with who is travelling." />
      <Loaded query={rides}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState icon={CalendarClock} title="No upcoming trips" action={publish} />
          ) : (
            <ol className="space-y-4">
              {list.map((ride) => {
                const riders = ride.requests.filter((r) => r.status === 'accepted')
                return (
                  <li key={ride.id} className="panel p-5">
                    <div className="flex flex-wrap items-start gap-x-8 gap-y-3">
                      <When ride={ride} large />
                      <div className="min-w-52 flex-1">
                        <Route from={ride.departure} to={ride.destination} />
                      </div>
                      <ButtonLink to={rideLink(ride)} variant="secondary" small>
                        Open ride
                      </ButtonLink>
                    </div>
                    <p className="border-line mt-4 border-t pt-3">
                      {riders.length ? (
                        <>
                          <span className="font-semibold">Travelling with you: </span>
                          {riders.map((r) => `${r.passenger.full_name} (${plural(r.seats, 'seat')})`).join(', ')}
                        </>
                      ) : (
                        <span className="text-muted">No confirmed passengers yet.</span>
                      )}
                    </p>
                  </li>
                )
              })}
            </ol>
          )
        }
      </Loaded>
    </>
  )
}

function CompleteButton({ ride }: { ride: Ride }) {
  const toast = useToast()
  const complete = useAction(() => api(`/rides/${ride.id}/complete`, 'POST'))
  return (
    <Button
      busy={complete.isPending}
      onClick={() =>
        complete.mutate(undefined, {
          onSuccess: () => toast.success('Ride completed.'),
          onError: toast.error,
        })
      }
    >
      Mark as completed
    </Button>
  )
}

export function DriverHistory() {
  const rides = useMyRides('history')
  return (
    <>
      <PageHeader title="Ride history" description="Departed, completed and cancelled rides." />
      <Loaded query={rides}>
        {(list) =>
          list.length ? (
            <RideList rides={list} to={rideLink} />
          ) : (
            <EmptyState icon={History} title="No past rides yet">
              Rides move here after they depart or are cancelled.
            </EmptyState>
          )
        }
      </Loaded>
    </>
  )
}

function Details({ ride }: { ride: Ride }) {
  const toast = useToast()
  const navigate = useNavigate()
  const cancel = useAction(() => api(`/rides/${ride.id}/cancel`, 'POST'))
  const open = ride.status === 'scheduled' && !ride.departed
  const current = ride.requests.filter((r) => ['pending', 'accepted', 'completed'].includes(r.status))
  const past = ride.requests.filter((r) => ['rejected', 'cancelled'].includes(r.status))

  return (
    <>
      <PageHeader
        title="Ride details"
        actions={
          <>
            {open && (
              <>
                <ButtonLink to={`/driver/rides/${ride.id}/edit`} variant="secondary">
                  Edit ride
                </ButtonLink>
                <ConfirmDialog
                  title="Cancel this ride?"
                  confirmLabel="Cancel ride"
                  danger
                  onConfirm={() =>
                    cancel.mutateAsync(undefined, {
                      onSuccess: () => {
                        toast.success('Ride cancelled. Passengers have been told.')
                        navigate('/driver/rides')
                      },
                      onError: toast.error,
                    })
                  }
                  trigger={<Button variant="danger">Cancel ride</Button>}
                >
                  Every request on it is cancelled and the passengers are notified. This cannot be
                  undone.
                </ConfirmDialog>
              </>
            )}
            {ride.status === 'scheduled' && ride.departed && <CompleteButton ride={ride} />}
          </>
        }
      />
      <section className="panel p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <When ride={ride} large />
          <Badge status={rideBadge(ride)} />
        </div>
        <div className="mt-4">
          <Route from={ride.departure} to={ride.destination} large />
        </div>
        <p className="text-muted mt-4">
          {ride.vehicle.display_name}, {ride.vehicle.registration_number}.{' '}
          {ride.available_seats} of {plural(ride.seats_offered, 'seat')} free. Fuel estimate{' '}
          {money(ride.fuel_expense)}.
        </p>
        {ride.notes && <p className="bg-paper mt-3 rounded-md p-3">{ride.notes}</p>}
      </section>

      <div className="mt-8 grid gap-8 lg:grid-cols-[1.5fr_1fr]">
        <section>
          <SectionTitle>Passengers and requests</SectionTitle>
          {current.length === 0 ? (
            <p className="panel text-muted p-5">No one has requested a seat yet.</p>
          ) : (
            <ul className="panel divide-line divide-y">
              {current.map((line) => (
                <li key={line.id} className="p-4">
                  <PassengerLine line={line} canReview={open} />
                </li>
              ))}
            </ul>
          )}
          {past.length > 0 && (
            <p className="text-muted mt-3 text-sm">
              {plural(past.length, 'request')} declined or cancelled.
            </p>
          )}
        </section>
        <section>
          <SectionTitle>Fuel split</SectionTitle>
          <div className="panel px-4 py-2">
            <ExpenseBreakdown expense={ride.expense} />
          </div>
        </section>
      </div>
    </>
  )
}

export function DriverRideDetails() {
  const { id = '' } = useParams()
  const ride = useRide(id)
  return <Loaded query={ride}>{(data) => <Details ride={data} />}</Loaded>
}
