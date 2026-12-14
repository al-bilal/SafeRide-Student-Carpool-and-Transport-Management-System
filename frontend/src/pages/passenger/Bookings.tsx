import { CalendarClock, CheckCircle2, History, Ticket } from 'lucide-react'
import { motion } from 'motion/react'
import { useLocation, useParams } from 'react-router'

import { PhoneLink } from '../../components/actions'
import { ConfirmDialog } from '../../components/overlays'
import { RideRow, Route, When } from '../../components/rides'
import { Badge, Button, ButtonLink, EmptyState, Loaded, PageHeader } from '../../components/ui'
import { useToast } from '../../hooks/useToast'
import { money, plural } from '../../lib/format'
import { api } from '../../services/api'
import { useAction, useBooking, useBookings } from '../../services/queries'
import type { Booking } from '../../types/api'

function CancelBooking({ booking }: { booking: Booking }) {
  const toast = useToast()
  const cancel = useAction(() => api(`/bookings/${booking.id}/cancel`, 'POST'))
  return (
    <ConfirmDialog
      title="Cancel this booking?"
      confirmLabel="Cancel booking"
      danger
      onConfirm={() =>
        cancel.mutateAsync(undefined, {
          onSuccess: () => toast.success('Booking cancelled.'),
          onError: toast.error,
        })
      }
      trigger={
        <Button variant="danger" small>
          Cancel booking
        </Button>
      }
    >
      Your {plural(booking.seats, 'seat')} on {booking.ride.departure} to {booking.ride.destination}{' '}
      will be given up and the driver will be told.
    </ConfirmDialog>
  )
}

function BookingList({ bookings }: { bookings: Booking[] }) {
  return (
    <ul className="space-y-3">
      {bookings.map((booking) => (
        <RideRow
          key={booking.id}
          ride={booking.ride}
          meta={<span className="text-muted text-sm">{booking.driver.full_name}</span>}
          badge={<Badge status={booking.status} />}
          aside={
            <p className="text-right">
              <span className="tnum font-display block text-xl font-bold">{money(booking.expense_share)}</span>
              <span className="text-muted text-sm">{plural(booking.seats, 'seat')}</span>
            </p>
          }
          footer={
            <div className="flex flex-wrap items-center justify-between gap-3">
              {booking.driver.phone && booking.status === 'accepted' ? (
                <PhoneLink phone={booking.driver.phone} />
              ) : (
                <span />
              )}
              <div className="flex gap-2">
                <ButtonLink to={`/passenger/bookings/${booking.id}`} variant="ghost" small>
                  View booking
                </ButtonLink>
                {booking.can_cancel && <CancelBooking booking={booking} />}
              </div>
            </div>
          }
        />
      ))}
    </ul>
  )
}

const findAction = <ButtonLink to="/passenger/find">Find a ride</ButtonLink>

export function MyBookings() {
  const bookings = useBookings()
  return (
    <>
      <PageHeader title="My bookings" description="Every request you have made and where it stands." />
      <Loaded query={bookings}>
        {(list) =>
          list.length ? (
            <BookingList bookings={list} />
          ) : (
            <EmptyState icon={Ticket} title="No bookings yet" action={findAction} />
          )
        }
      </Loaded>
    </>
  )
}

export function PassengerUpcoming() {
  const bookings = useBookings('accepted')
  return (
    <>
      <PageHeader title="Upcoming trips" description="Confirmed seats, soonest first." />
      <Loaded query={bookings}>
        {(list) => {
          const upcoming = list.filter((b) => !b.departed).reverse()
          return upcoming.length ? (
            <BookingList bookings={upcoming} />
          ) : (
            <EmptyState icon={CalendarClock} title="No upcoming trips" action={findAction}>
              Trips appear after a driver accepts your request.
            </EmptyState>
          )
        }}
      </Loaded>
    </>
  )
}

export function PassengerHistory() {
  const bookings = useBookings()
  return (
    <>
      <PageHeader title="Ride history" description="Past, declined and cancelled journeys." />
      <Loaded query={bookings}>
        {(list) => {
          const past = list.filter(
            (b) => b.departed || !['pending', 'accepted'].includes(b.status),
          )
          return past.length ? (
            <BookingList bookings={past} />
          ) : (
            <EmptyState icon={History} title="No past journeys yet" />
          )
        }}
      </Loaded>
    </>
  )
}

const headlines: Record<Booking['status'], string> = {
  pending: 'Waiting for the driver to answer',
  accepted: 'Your seat is confirmed',
  rejected: 'The driver declined this request',
  cancelled: 'This booking was cancelled',
  completed: 'Trip completed',
}

export function BookingConfirmation() {
  const { id = '' } = useParams()
  const sent = (useLocation().state as { sent?: boolean } | null)?.sent
  const query = useBooking(id)
  return (
    <>
      <PageHeader title="Booking confirmation" />
      <Loaded query={query}>
        {(booking) => (
          <motion.article
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            className="panel max-w-xl overflow-hidden"
          >
            <div className="bg-navy p-5 text-white">
              {sent && booking.status === 'pending' && (
                <p className="text-mint flex items-center gap-2 font-semibold">
                  <CheckCircle2 className="size-5" aria-hidden /> Request sent
                </p>
              )}
              <h2 className="text-2xl font-bold">{headlines[booking.status]}</h2>
              <p className="tnum mt-1 text-sm text-white/70">Reference {booking.id}</p>
            </div>
            <div className="p-5">
              <div className="flex items-start justify-between gap-3">
                <When ride={booking.ride} large />
                <Badge status={booking.status} />
              </div>
              <div className="mt-4">
                <Route from={booking.ride.departure} to={booking.ride.destination} large />
              </div>
            </div>
            <dl className="border-line-strong divide-line divide-y border-t border-dashed px-5">
              {[
                ['Driver', booking.driver.full_name],
                ['Car', `${booking.vehicle.display_name}, ${booking.vehicle.registration_number}`],
                ['Seats', String(booking.seats)],
                [booking.status === 'pending' ? 'Share if accepted' : 'Your share', money(booking.expense_share)],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between gap-4 py-2.5">
                  <dt className="text-muted">{label}</dt>
                  <dd className="text-right font-semibold">{value}</dd>
                </div>
              ))}
              {booking.driver.phone && (
                <div className="flex justify-between gap-4 py-2.5">
                  <dt className="text-muted">Driver’s mobile</dt>
                  <dd>
                    <PhoneLink phone={booking.driver.phone} />
                  </dd>
                </div>
              )}
            </dl>
            <div className="border-line flex flex-wrap gap-2 border-t p-5">
              <ButtonLink to="/passenger/bookings">All my bookings</ButtonLink>
              <ButtonLink to={`/passenger/rides/${booking.ride.id}`} variant="secondary">
                Ride details
              </ButtonLink>
              {booking.can_cancel && <CancelBooking booking={booking} />}
            </div>
          </motion.article>
        )}
      </Loaded>
    </>
  )
}
