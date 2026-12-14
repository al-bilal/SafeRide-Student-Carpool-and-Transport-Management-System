import { Inbox, Users } from 'lucide-react'
import { Link } from 'react-router'

import { PassengerLine, PhoneLink } from '../../components/actions'
import { EmptyState, Loaded, PageHeader } from '../../components/ui'
import { dayLabel, money, timeLabel } from '../../lib/format'
import { useBookings } from '../../services/queries'
import type { Booking } from '../../types/api'

function RideLink({ booking }: { booking: Booking }) {
  const { ride } = booking
  return (
    <Link to={`/driver/rides/${ride.id}`} className="hover:text-teal font-semibold underline">
      {ride.departure} to {ride.destination}, {dayLabel(ride.travel_date)}{' '}
      {timeLabel(ride.departure_time)}
    </Link>
  )
}

export function Requests() {
  const bookings = useBookings('pending')
  return (
    <>
      <PageHeader
        title="Booking requests"
        description="A seat is taken only when you accept a request."
      />
      <Loaded query={bookings}>
        {(list) => {
          const waiting = list.filter((booking) => !booking.departed)
          return waiting.length === 0 ? (
            <EmptyState icon={Inbox} title="No requests waiting">
              New requests from passengers appear here.
            </EmptyState>
          ) : (
            <ul className="space-y-3">
              {waiting.map((booking) => (
                <li key={booking.id} className="panel">
                  <div className="border-line border-b border-dashed px-4 py-2.5">
                    <RideLink booking={booking} />
                    <span className="text-muted">
                      {' '}
                      ({booking.ride.available_seats} free)
                    </span>
                  </div>
                  <div className="p-4">
                    <PassengerLine line={booking} canReview />
                  </div>
                </li>
              ))}
            </ul>
          )
        }}
      </Loaded>
    </>
  )
}

export function Passengers() {
  const bookings = useBookings('accepted')
  return (
    <>
      <PageHeader title="Confirmed passengers" description="Everyone with a seat on your rides." />
      <Loaded query={bookings}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState icon={Users} title="No confirmed passengers">
              Accept a booking request to see the passenger here.
            </EmptyState>
          ) : (
            <div className="panel overflow-hidden">
              <table className="w-full text-left max-md:block">
                <thead className="bg-paper text-muted text-sm max-md:hidden">
                  <tr>
                    {['Passenger', 'Ride', 'Mobile', 'Seats', 'Share'].map((heading) => (
                      <th key={heading} scope="col" className="px-4 py-2.5 font-semibold">
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-line divide-y max-md:block">
                  {list.map((booking) => (
                    <tr key={booking.id} className="max-md:block max-md:p-4 [&>td]:align-top md:[&>td]:px-4 md:[&>td]:py-3">
                      <td className="font-bold max-md:block">{booking.passenger.full_name}</td>
                      <td className="max-md:block">
                        <RideLink booking={booking} />
                      </td>
                      <td className="whitespace-nowrap max-md:block">
                        {booking.passenger.phone && <PhoneLink phone={booking.passenger.phone} />}
                      </td>
                      <td className="tnum max-md:inline-block max-md:pr-4">
                        {booking.seats}
                        <span className="md:hidden"> seat(s)</span>
                      </td>
                      <td className="tnum font-semibold whitespace-nowrap max-md:inline-block">
                        {money(booking.expense_share)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </Loaded>
    </>
  )
}
