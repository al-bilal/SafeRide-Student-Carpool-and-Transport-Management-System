import clsx from 'clsx'
import { ArrowUpDown, Search } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router'

import { LocationList } from '../../components/LocationList'
import { Button, Input, Select } from '../../components/ui'
import { isoDate } from '../../lib/format'
import { query } from '../../services/api'
import { useMeta } from '../../services/queries'

export interface Criteria {
  departure: string
  destination: string
  travel_date: string
  seats: string
}

/** Search criteria live in the URL, so results can be reloaded, shared and revisited. */
export function SearchForm({ initial, compact }: { initial?: Partial<Criteria>; compact?: boolean }) {
  const navigate = useNavigate()
  const meta = useMeta()
  const form = useForm<Criteria>({
    defaultValues: { departure: '', destination: '', travel_date: '', seats: '1', ...initial },
  })
  const seatOptions = Array.from({ length: meta.data?.max_seats_per_request ?? 4 }, (_, i) => i + 1)

  function swap() {
    const { departure, destination } = form.getValues()
    form.setValue('departure', destination)
    form.setValue('destination', departure)
  }

  return (
    <form
      role="search"
      onSubmit={form.handleSubmit((values) => navigate(`/passenger/results${query({ ...values })}`))}
      className={clsx('grid gap-4 sm:grid-cols-2', compact && 'lg:grid-cols-[1fr_1fr_11rem_6rem_auto] lg:items-end')}
    >
      <LocationList />
      <Input label="From" list="locations" placeholder="Any departure" {...form.register('departure')} />
      <Input label="To" list="locations" placeholder="Any destination" {...form.register('destination')} />
      <Input label="Date" type="date" min={isoDate(new Date())} {...form.register('travel_date')} />
      <Select label="Seats" {...form.register('seats')}>
        {seatOptions.map((count) => (
          <option key={count} value={count}>
            {count}
          </option>
        ))}
      </Select>
      <div className={clsx('flex gap-2', !compact && 'sm:col-span-2')}>
        <Button type="submit" className={compact ? 'flex-1' : undefined}>
          <Search className="size-4" aria-hidden /> Search
        </Button>
        {!compact && (
          <Button variant="secondary" onClick={swap}>
            <ArrowUpDown className="size-4" aria-hidden /> Swap direction
          </Button>
        )}
      </div>
    </form>
  )
}
