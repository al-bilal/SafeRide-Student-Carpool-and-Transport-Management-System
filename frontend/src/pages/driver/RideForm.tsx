import { zodResolver } from '@hookform/resolvers/zod'
import { Car, Lock } from 'lucide-react'
import { useForm, useWatch } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router'
import { z } from 'zod'

import { Button, ButtonLink, EmptyState, Input, Loaded, PageHeader, Select, Textarea } from '../../components/ui'
import { useToast } from '../../hooks/useToast'
import { applyServerError } from '../../lib/forms'
import { isoDate } from '../../lib/format'
import { api } from '../../services/api'
import { useAction, useMeta, useRide, useVehicles } from '../../services/queries'
import type { Ride, Vehicle } from '../../types/api'
import { LocationList } from '../../components/LocationList'

export const rideSchema = z
  .object({
    vehicle_id: z.string().min(1, 'Choose a vehicle.'),
    departure: z.string().trim().min(2, 'Enter where you start.'),
    destination: z.string().trim().min(2, 'Enter where you are going.'),
    travel_date: z.string().min(1, 'Choose a date.'),
    departure_time: z.string().min(1, 'Choose a time.'),
    seats_offered: z.number('Enter a number of seats.').int('Use a whole number.').min(1, 'Offer at least 1 seat.'),
    fuel_expense: z
      .string()
      .trim()
      .regex(/^\d+(\.\d{1,2})?$/, 'Enter an amount in rupees, for example 1200.'),
    notes: z.string().max(300, 'Keep notes under 300 characters.'),
  })
  .refine((v) => v.departure.trim().toLowerCase() !== v.destination.trim().toLowerCase(), {
    path: ['destination'],
    message: 'Departure and destination must be different.',
  })
type Values = z.infer<typeof rideSchema>

function RideForm({ vehicles, ride }: { vehicles: Vehicle[]; ride?: Ride }) {
  const navigate = useNavigate()
  const toast = useToast()
  const meta = useMeta()
  const locked = Boolean(ride && ride.booked_seats > 0)
  const save = useAction((values: Values) =>
    ride
      ? api<Ride>(`/rides/${ride.id}`, 'PATCH', values)
      : api<Ride>('/rides', 'POST', values),
  )
  const form = useForm<Values>({
    resolver: zodResolver(rideSchema),
    defaultValues: ride
      ? {
          vehicle_id: ride.vehicle.id,
          departure: ride.departure,
          destination: ride.destination,
          travel_date: ride.travel_date,
          departure_time: ride.departure_time,
          seats_offered: ride.seats_offered,
          fuel_expense: ride.fuel_expense,
          notes: ride.notes,
        }
      : {
          vehicle_id: vehicles[0].id,
          departure: '',
          destination: '',
          travel_date: '',
          departure_time: '',
          seats_offered: Math.min(3, vehicles[0].seating_capacity - 1),
          fuel_expense: '',
          notes: '',
        },
  })
  const { errors } = form.formState
  const vehicleId = useWatch({ control: form.control, name: 'vehicle_id' })
  const vehicle = vehicles.find((item) => item.id === vehicleId) ?? vehicles[0]
  const today = new Date()
  const last = new Date(today)
  last.setDate(today.getDate() + (meta.data?.max_days_ahead ?? 90))

  const submit = form.handleSubmit(async (values) => {
    try {
      const saved = await save.mutateAsync(values)
      toast.success(ride ? 'Ride updated.' : 'Ride published.')
      navigate(`/driver/rides/${saved.id}`)
    } catch (error) {
      applyServerError(form, error)
    }
  })

  return (
    <form onSubmit={submit} noValidate className="panel max-w-2xl p-5 sm:p-6">
      {errors.root && (
        <p role="alert" className="bg-danger-soft text-danger mb-5 rounded-md px-4 py-3 font-semibold">
          {errors.root.message}
        </p>
      )}
      {locked && (
        <p className="bg-amber-soft text-amber mb-5 flex gap-2 rounded-md px-4 py-3">
          <Lock className="mt-0.5 size-5 shrink-0" aria-hidden />
          Passengers are confirmed, so the route, time and car cannot change. To change them, cancel
          this ride and publish a new one.
        </p>
      )}
      <LocationList />
      <div className="space-y-5">
        <div className="grid gap-5 sm:grid-cols-2">
          <Input label="Departure" list="locations" readOnly={locked} placeholder="Johar Town" error={errors.departure?.message} {...form.register('departure')} />
          <Input label="Destination" list="locations" readOnly={locked} placeholder="University of Lahore" error={errors.destination?.message} {...form.register('destination')} />
          <Input label="Travel date" type="date" readOnly={locked} min={isoDate(today)} max={isoDate(last)} error={errors.travel_date?.message} {...form.register('travel_date')} />
          <Input label="Departure time" type="time" readOnly={locked} error={errors.departure_time?.message} {...form.register('departure_time')} />
        </div>
        {locked ? (
          <p>
            <span className="font-semibold">Vehicle:</span> {ride?.vehicle.display_name}
          </p>
        ) : (
          <Select label="Vehicle" error={errors.vehicle_id?.message} {...form.register('vehicle_id')}>
            {vehicles.map((item) => (
              <option key={item.id} value={item.id}>
                {item.display_name} ({item.registration_number})
              </option>
            ))}
          </Select>
        )}
        <div className="grid gap-5 sm:grid-cols-2">
          <Input
            label="Seats offered"
            type="number"
            inputMode="numeric"
            min={1}
            max={vehicle.seating_capacity - 1}
            hint={`This car can offer up to ${vehicle.seating_capacity - 1}.`}
            error={errors.seats_offered?.message}
            {...form.register('seats_offered', { valueAsNumber: true })}
          />
          <Input
            label="Estimated fuel expense (Rs.)"
            inputMode="decimal"
            hint="For the whole trip. It is split equally with confirmed passengers."
            error={errors.fuel_expense?.message}
            {...form.register('fuel_expense')}
          />
        </div>
        <Textarea label="Notes (optional)" placeholder="Pickup point, luggage, anything useful" error={errors.notes?.message} {...form.register('notes')} />
      </div>
      <div className="mt-6 flex gap-2">
        <Button type="submit" busy={save.isPending}>
          {ride ? 'Save changes' : 'Publish ride'}
        </Button>
        <ButtonLink to={ride ? `/driver/rides/${ride.id}` : '/driver'} variant="secondary">
          Cancel
        </ButtonLink>
      </div>
    </form>
  )
}

const needVehicle = (
  <EmptyState
    icon={Car}
    title="Add a vehicle first"
    action={<ButtonLink to="/driver/vehicles/new">Add vehicle</ButtonLink>}
  >
    A ride needs a registered car.
  </EmptyState>
)

export function PublishRide() {
  const vehicles = useVehicles()
  return (
    <>
      <PageHeader title="Publish a ride" description="Offer your spare seats for one trip." />
      <Loaded query={vehicles}>
        {(list) => (list.length ? <RideForm vehicles={list} /> : needVehicle)}
      </Loaded>
    </>
  )
}

export function EditRide() {
  const { id = '' } = useParams()
  const ride = useRide(id)
  const vehicles = useVehicles()
  return (
    <>
      <PageHeader title="Edit ride" />
      <Loaded query={ride}>
        {(current) => (
          <Loaded query={vehicles}>
            {(list) =>
              current.status !== 'scheduled' || current.departed ? (
                <EmptyState
                  icon={Lock}
                  title="This ride can no longer be edited"
                  action={<ButtonLink to={`/driver/rides/${current.id}`}>Back to ride</ButtonLink>}
                />
              ) : list.length ? (
                <RideForm vehicles={list} ride={current} />
              ) : (
                needVehicle
              )
            }
          </Loaded>
        )}
      </Loaded>
    </>
  )
}
