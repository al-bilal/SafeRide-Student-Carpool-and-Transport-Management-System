import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { Bell } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { ActivityFeed } from '../../components/ActivityFeed'
import { Button, EmptyState, Input, Loaded, PageHeader, SectionTitle } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { useToast } from '../../hooks/useToast'
import { applyServerError } from '../../lib/forms'
import { api } from '../../services/api'
import { useAction, useNotifications } from '../../services/queries'

const profileSchema = z.object({
  full_name: z.string().trim().min(3, 'Enter your full name.'),
  phone: z.string().trim().min(11, 'Enter a mobile number such as 0300 1234567.'),
})

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Enter your current password.'),
  new_password: z
    .string()
    .min(8, 'Use at least 8 characters.')
    .regex(/[A-Za-z]/, 'Include at least one letter.')
    .regex(/\d/, 'Include at least one number.'),
})

export function Profile() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const save = useAction((values: z.infer<typeof profileSchema>) => api('/users/me', 'PATCH', values))
  const profile = useForm({
    resolver: zodResolver(profileSchema),
    values: { full_name: user?.full_name ?? '', phone: user?.phone ?? '' },
  })
  const password = useForm({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: '', new_password: '' },
  })

  const saveProfile = profile.handleSubmit(async (values) => {
    try {
      await save.mutateAsync(values)
      toast.success('Profile saved.')
    } catch (error) {
      applyServerError(profile, error)
    }
  })

  const changePassword = password.handleSubmit(async (values) => {
    try {
      await api('/users/me/password', 'POST', values)
      toast.success('Password changed. Log in with the new one.')
      // The route guard then shows the login page and returns here afterwards.
      await logout()
    } catch (error) {
      applyServerError(password, error)
    }
  })

  return (
    <>
      <PageHeader title="Profile" />
      <div className="grid gap-8 lg:grid-cols-2">
        <section>
          <SectionTitle>Your details</SectionTitle>
          <dl className="panel divide-line mb-4 divide-y px-4">
            {[
              ['University email', user?.email],
              ['Student ID', user?.student_id],
              ['Role', user?.role === 'driver' ? 'Driver' : 'Passenger'],
            ].map(([label, value]) => (
              <div key={label} className="flex flex-wrap justify-between gap-2 py-2.5">
                <dt className="text-muted">{label}</dt>
                <dd className="font-semibold break-all">{value}</dd>
              </div>
            ))}
          </dl>
          <form onSubmit={saveProfile} noValidate className="panel space-y-4 p-4">
            {profile.formState.errors.root && (
              <p role="alert" className="text-danger">{profile.formState.errors.root.message}</p>
            )}
            <Input label="Full name" error={profile.formState.errors.full_name?.message} {...profile.register('full_name')} />
            <Input label="Mobile number" type="tel" error={profile.formState.errors.phone?.message} {...profile.register('phone')} />
            <Button type="submit" busy={save.isPending}>Save profile</Button>
          </form>
        </section>
        <section>
          <SectionTitle>Change password</SectionTitle>
          <form onSubmit={changePassword} noValidate className="panel space-y-4 p-4">
            {password.formState.errors.root && (
              <p role="alert" className="text-danger">{password.formState.errors.root.message}</p>
            )}
            <Input label="Current password" type="password" autoComplete="current-password" error={password.formState.errors.current_password?.message} {...password.register('current_password')} />
            <Input label="New password" type="password" autoComplete="new-password" hint="This signs you out everywhere." error={password.formState.errors.new_password?.message} {...password.register('new_password')} />
            <Button type="submit" variant="secondary" busy={password.formState.isSubmitting}>
              Change password
            </Button>
          </form>
        </section>
      </div>
    </>
  )
}

export function Notifications() {
  const notifications = useNotifications()
  const client = useQueryClient()
  const toast = useToast()
  const markRead = useAction(() => api('/notifications/read', 'POST'))
  const unread = notifications.data?.some((item) => !item.read)

  return (
    <>
      <PageHeader
        title="Notifications"
        actions={
          unread && (
            <Button
              variant="secondary"
              busy={markRead.isPending}
              onClick={() =>
                markRead.mutate(undefined, {
                  onSuccess: () => void client.invalidateQueries({ queryKey: ['session'] }),
                  onError: toast.error,
                })
              }
            >
              Mark all as read
            </Button>
          )
        }
      />
      <Loaded query={notifications}>
        {(items) =>
          items.length ? (
            <div className="panel p-5">
              <ActivityFeed items={items} />
            </div>
          ) : (
            <EmptyState icon={Bell} title="No notifications" />
          )
        }
      </Loaded>
    </>
  )
}
