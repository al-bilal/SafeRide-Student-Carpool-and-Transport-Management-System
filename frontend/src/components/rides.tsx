import clsx from 'clsx'
import { ArrowRight, Users } from 'lucide-react'
import { motion } from 'motion/react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'

import { dayLabel, money, plural, timeLabel } from '../lib/format'
import type { Expense, Ride, RideSummary } from '../types/api'
import { Badge } from './ui'

/** The two stops joined by a line: SafeRide's signature element. */
export function Route({ from, to, large }: { from: string; to: string; large?: boolean }) {
  return (
    <div className={clsx('relative min-w-0 pl-6', large && 'text-xl sm:text-2xl')}>
      <span aria-hidden className="bg-line-strong absolute top-3 bottom-3 left-[5px] w-0.5" />
      <span
        aria-hidden
        className="border-teal bg-surface absolute top-[0.45em] left-0 size-3 rounded-full border-[3px]"
      />
      <span aria-hidden className="bg-teal absolute bottom-[0.45em] left-0 size-3 rounded-full" />
      <p className="truncate font-semibold" title={from}>
        <span className="sr-only">From </span>
        {from}
      </p>
      <p className={clsx('truncate font-semibold', large ? 'mt-3' : 'mt-1')} title={to}>
        <span className="sr-only">to </span>
        {to}
      </p>
    </div>
  )
}

export function When({ ride, large }: { ride: RideSummary; large?: boolean }) {
  return (
    <div className="shrink-0">
      <p
        className={clsx(
          'tnum font-display font-bold whitespace-nowrap',
          large ? 'text-3xl' : 'text-xl',
        )}
      >
        {timeLabel(ride.departure_time)}
      </p>
      <p className="text-muted text-sm font-semibold">{dayLabel(ride.travel_date)}</p>
    </div>
  )
}

export function rideBadge(ride: RideSummary & { departed?: boolean }) {
  if (ride.status !== 'scheduled') return ride.status
  if (ride.departed) return 'departed' as const
  return ride.available_seats === 0 ? ('full' as const) : ride.status
}

export function Seats({ ride }: { ride: RideSummary }) {
  return (
    <span className="text-muted inline-flex items-center gap-1.5 text-sm whitespace-nowrap">
      <Users className="size-4" aria-hidden />
      {ride.status === 'completed'
        ? `${ride.booked_seats} of ${plural(ride.seats_offered, 'seat')} filled`
        : `${ride.available_seats} of ${plural(ride.seats_offered, 'seat')} free`}
    </span>
  )
}

interface RowProps {
  ride: RideSummary & { departed?: boolean }
  to?: string
  /** Right-hand column, such as a price. */
  aside?: ReactNode
  meta?: ReactNode
  footer?: ReactNode
  badge?: ReactNode
}

/** One ride as a ticket-like row: time, route, details, then the price or status. */
export function RideRow({ ride, to, aside, meta, footer, badge }: RowProps) {
  return (
    <motion.li
      layout="position"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className={clsx('panel relative', to && 'hover:border-teal transition-colors')}
    >
      <div className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:gap-6 sm:px-5">
        <div className="sm:w-28">
          <When ride={ride} />
        </div>
        <div className="min-w-0 flex-1">
          <Route from={ride.departure} to={ride.destination} />
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 pl-6">
            {meta}
            <Seats ride={ride} />
          </div>
        </div>
        <div className="border-line flex items-center justify-between gap-4 border-t pt-3 sm:flex-col sm:items-end sm:border-t-0 sm:pt-0">
          {badge ?? <Badge status={rideBadge(ride)} />}
          {aside}
          {to && (
            <Link
              to={to}
              className="text-teal inline-flex items-center gap-1 font-semibold after:absolute after:inset-0"
              aria-label={`View ride from ${ride.departure} to ${ride.destination}, ${dayLabel(ride.travel_date)} ${timeLabel(ride.departure_time)}`}
            >
              Details <ArrowRight className="size-4" aria-hidden />
            </Link>
          )}
        </div>
      </div>
      {footer && <div className="border-line relative z-10 border-t px-4 py-3 sm:px-5">{footer}</div>}
    </motion.li>
  )
}

export function RideList({ rides, to }: { rides: Ride[]; to: (ride: Ride) => string }) {
  return (
    <ul className="space-y-3">
      {rides.map((ride) => (
        <RideRow
          key={ride.id}
          ride={ride}
          to={to(ride)}
          meta={<span className="text-muted text-sm">{ride.vehicle.display_name}</span>}
          aside={<span className="tnum font-semibold">{money(ride.fuel_expense)} fuel</span>}
        />
      ))}
    </ul>
  )
}

/** Receipt-style split of one ride's fuel estimate. */
export function ExpenseBreakdown({ expense }: { expense: Expense }) {
  const rows = [
    ['Estimated fuel for the trip', money(expense.total)],
    [
      'People sharing',
      `${expense.participants} (driver + ${plural(expense.passenger_seats, 'passenger seat')})`,
    ],
    ['Each passenger seat pays', money(expense.seat_share)],
    ['Passengers pay together', money(expense.passengers_total)],
    ['Driver pays', money(expense.driver_share)],
  ]
  return (
    <div>
      <dl className="tnum divide-line divide-y divide-dashed">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 py-2">
            <dt className="text-muted">{label}</dt>
            <dd className="text-right font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="text-muted mt-2 text-sm">
        An estimate only. SafeRide does not take payments; settle directly with each other.
      </p>
    </div>
  )
}
