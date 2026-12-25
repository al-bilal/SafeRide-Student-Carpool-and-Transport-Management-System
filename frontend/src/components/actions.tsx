import { Check, Phone, X } from 'lucide-react'

import { useToast } from '../hooks/useToast'
import { money, plural } from '../lib/format'
import { api } from '../services/api'
import { useAction } from '../services/queries'
import type { Booking, BookingStatus, Money } from '../types/api'
import { ConfirmDialog } from './overlays'
import { Badge, Button } from './ui'

interface SeatLine {
  id: string
  seats: number
  status: BookingStatus
  expense_share: Money
  passenger: { full_name: string; student_id: string; phone: string | null }
}

export function PhoneLink({ phone }: { phone: string }) {
  return (
    <a href={`tel:${phone}`} className="text-teal inline-flex items-center gap-1.5 font-semibold">
      <Phone className="size-4" aria-hidden />
      {phone}
    </a>
  )
}

/** One passenger's request as the driver sees it, with accept and reject. */
export function PassengerLine({ line, canReview }: { line: SeatLine; canReview: boolean }) {
  const toast = useToast()
  const review = useAction((verb: 'accept' | 'reject') =>
    api<Booking>(`/bookings/${line.id}/${verb}`, 'POST'),
  )
  const name = line.passenger.full_name

  function run(verb: 'accept' | 'reject') {
    review.mutate(verb, {
      onSuccess: () =>
        toast.success(verb === 'accept' ? `${name} is confirmed.` : `Request from ${name} declined.`),
      onError: toast.error,
    })
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="min-w-0">
        <p className="font-bold">{name}</p>
        <p className="text-muted text-sm">
          {line.passenger.student_id}, {plural(line.seats, 'seat')},{' '}
          {line.status === 'pending' ? 'would pay ' : 'share '}
          <span className="tnum">{money(line.expense_share)}</span>
        </p>
        {line.passenger.phone && <PhoneLink phone={line.passenger.phone} />}
      </div>
      {line.status === 'pending' && canReview ? (
        <div className="flex gap-2">
          <Button
            small
            busy={review.isPending && review.variables === 'accept'}
            disabled={review.isPending}
            onClick={() => run('accept')}
            aria-label={`Accept ${name}`}
          >
            <Check className="size-4" aria-hidden /> Accept
          </Button>
          <ConfirmDialog
            title={`Decline ${name}?`}
            confirmLabel="Decline request"
            danger
            onConfirm={async () => run('reject')}
            trigger={
              <Button small variant="danger" disabled={review.isPending} aria-label={`Reject ${name}`}>
                <X className="size-4" aria-hidden /> Reject
              </Button>
            }
          >
            They will be told the request was declined.
          </ConfirmDialog>
        </div>
      ) : (
        <Badge status={line.status} />
      )}
    </div>
  )
}
