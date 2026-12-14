import { zodResolver } from '@hookform/resolvers/zod'
import { Car, Pencil, Plus, Trash2 } from 'lucide-react'
import { useForm, useWatch } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router'
import { z } from 'zod'

import { ConfirmDialog } from '../../components/overlays'
import { Button, ButtonLink, EmptyState, Input, Loaded, PageHeader, Select } from '../../components/ui'
import { useToast } from '../../hooks/useToast'
import { applyServerError } from '../../lib/forms'
import { api } from '../../services/api'
import { useAction, useMeta, useVehicles } from '../../services/queries'
import type { Vehicle } from '../../types/api'

export function Vehicles() {
  const vehicles = useVehicles()
  const toast = useToast()
  const remove = useAction((id: string) => api(`/vehicles/${id}`, 'DELETE'))

  return (
    <>
      <PageHeader
        title="Vehicles"
        description="The cars you can publish rides with."
        actions={
          <ButtonLink to="/driver/vehicles/new">
            <Plus className="size-4" aria-hidden /> Add vehicle
          </ButtonLink>
        }
      />
      <Loaded query={vehicles}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState icon={Car} title="No vehicles yet">
              Add your car to start publishing rides.
            </EmptyState>
          ) : (
            <ul className="panel divide-line divide-y">
              {list.map((vehicle) => (
                <li key={vehicle.id} className="flex flex-wrap items-center gap-4 p-4 sm:px-5">
                  <span className="border-ink font-display tnum rounded border-2 px-2.5 py-1 font-bold tracking-wide">
                    {vehicle.registration_number}
                  </span>
                  <div className="min-w-44 flex-1">
                    <h2 className="text-lg font-bold">{vehicle.display_name}</h2>
                    <p className="text-muted">
                      <span className="capitalize">{vehicle.vehicle_type}</span>, seats{' '}
                      {vehicle.seating_capacity} including you
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <ButtonLink
                      to={`/driver/vehicles/${vehicle.id}/edit`}
                      variant="secondary"
                      small
                      aria-label={`Edit ${vehicle.registration_number}`}
                    >
                      <Pencil className="size-4" aria-hidden /> Edit
                    </ButtonLink>
                    <ConfirmDialog
                      title={`Remove ${vehicle.registration_number}?`}
                      confirmLabel="Remove vehicle"
                      danger
                      onConfirm={() =>
                        remove.mutateAsync(vehicle.id, {
                          onSuccess: () => toast.success('Vehicle removed.'),
                          onError: toast.error,
                        })
                      }
                      trigger={
                        <Button variant="danger" small aria-label={`Remove ${vehicle.registration_number}`}>
                          <Trash2 className="size-4" aria-hidden /> Remove
                        </Button>
                      }
                    >
                      Past rides keep their record of this car. A car with scheduled rides cannot be
                      removed.
                    </ConfirmDialog>
                  </div>
                </li>
              ))}
            </ul>
          )
        }
      </Loaded>
    </>
  )
}

const schema = z.object({
  make: z.string().trim().min(1, 'Enter the make, for example Toyota.'),
  model: z.string().trim().min(1, 'Enter the model, for example Corolla.'),
  registration_number: z.string().trim().min(3, 'Enter the registration number.'),
  color: z.string().trim().min(1, 'Enter the color.'),
  vehicle_type: z.enum(['hatchback', 'sedan', 'suv', 'van']),
  seating_capacity: z.number('Enter a number of seats.').int('Use a whole number.').min(2, 'At least 2.'),
})
type Values = z.infer<typeof schema>

function VehicleForm({ vehicle }: { vehicle?: Vehicle }) {
  const navigate = useNavigate()
  const toast = useToast()
  const meta = useMeta()
  const save = useAction((values: Values) =>
    vehicle
      ? api(`/vehicles/${vehicle.id}`, 'PATCH', values)
      : api('/vehicles', 'POST', values),
  )
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: vehicle ?? {
      make: '',
      model: '',
      registration_number: '',
      color: '',
      vehicle_type: 'sedan',
      seating_capacity: 5,
    },
  })
  const { errors } = form.formState
  const type = useWatch({ control: form.control, name: 'vehicle_type' })
  const limit = meta.data?.vehicle_capacity_limits[type]

  const submit = form.handleSubmit(async (values) => {
    try {
      await save.mutateAsync(values)
      toast.success(vehicle ? 'Vehicle updated.' : 'Vehicle added.')
      navigate('/driver/vehicles')
    } catch (error) {
      applyServerError(form, error)
    }
  })

  return (
    <form onSubmit={submit} noValidate className="panel max-w-2xl space-y-5 p-5 sm:p-6">
      {errors.root && (
        <p role="alert" className="text-danger font-semibold">
          {errors.root.message}
        </p>
      )}
      <div className="grid gap-5 sm:grid-cols-2">
        <Input label="Make" placeholder="Toyota" error={errors.make?.message} {...form.register('make')} />
        <Input label="Model" placeholder="Corolla" error={errors.model?.message} {...form.register('model')} />
        <Input
          label="Registration number"
          placeholder="LEA-1234"
          error={errors.registration_number?.message}
          {...form.register('registration_number')}
        />
        <Input label="Color" placeholder="White" error={errors.color?.message} {...form.register('color')} />
        <Select label="Vehicle type" error={errors.vehicle_type?.message} {...form.register('vehicle_type')}>
          <option value="hatchback">Hatchback</option>
          <option value="sedan">Sedan</option>
          <option value="suv">SUV</option>
          <option value="van">Van</option>
        </Select>
        <Input
          label="Seats including driver"
          type="number"
          inputMode="numeric"
          min={2}
          max={limit}
          hint={limit ? `Between 2 and ${limit} for this type.` : undefined}
          error={errors.seating_capacity?.message}
          {...form.register('seating_capacity', { valueAsNumber: true })}
        />
      </div>
      <div className="flex gap-2">
        <Button type="submit" busy={save.isPending}>
          {vehicle ? 'Save changes' : 'Add vehicle'}
        </Button>
        <ButtonLink to="/driver/vehicles" variant="secondary">
          Cancel
        </ButtonLink>
      </div>
    </form>
  )
}

export function AddVehicle() {
  return (
    <>
      <PageHeader title="Add vehicle" />
      <VehicleForm />
    </>
  )
}

export function EditVehicle() {
  const { id = '' } = useParams()
  const vehicles = useVehicles()
  return (
    <>
      <PageHeader title="Edit vehicle" />
      <Loaded query={vehicles}>
        {(list) => {
          const vehicle = list.find((item) => item.id === id)
          return vehicle ? (
            <VehicleForm vehicle={vehicle} />
          ) : (
            <EmptyState
              icon={Car}
              title="Vehicle not found"
              action={<ButtonLink to="/driver/vehicles">Back to vehicles</ButtonLink>}
            />
          )
        }}
      </Loaded>
    </>
  )
}
