import { zodResolver } from '@hookform/resolvers/zod'
import { Car, ChevronRight, Search } from 'lucide-react'
import type { ReactNode } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation, useNavigate, useParams } from 'react-router'
import { z } from 'zod'

import { Button, Input } from '../../components/ui'
import { homeFor, useAuth } from '../../hooks/useAuth'
import { applyServerError } from '../../lib/forms'

function AuthFrame({ title, intro, children }: { title: string; intro: ReactNode; children: ReactNode }) {
  return (
    <div className="mx-auto max-w-lg px-4 py-12 sm:py-16">
      <h1 className="text-3xl font-extrabold">{title}</h1>
      <p className="text-muted mt-2">{intro}</p>
      <div className="mt-8">{children}</div>
    </div>
  )
}

function FormError({ message }: { message?: string }) {
  if (!message) return null
  return (
    <p role="alert" className="bg-danger-soft text-danger rounded-md px-4 py-3 font-semibold">
      {message}
    </p>
  )
}

const loginSchema = z.object({
  email: z.string().trim().min(1, 'Enter your university email.'),
  password: z.string().min(1, 'Enter your password.'),
})

export function Login() {
  const { user, expired, login } = useAuth()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from
  const form = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) })
  const { errors, isSubmitting } = form.formState

  if (user) return <Navigate to={from?.startsWith(homeFor(user)) ? from : homeFor(user)} replace />

  const submit = form.handleSubmit(async ({ email, password }) => {
    try {
      const signedIn = await login(email, password)
      navigate(from?.startsWith(homeFor(signedIn)) ? from : homeFor(signedIn), { replace: true })
    } catch (error) {
      applyServerError(form, error)
    }
  })

  return (
    <AuthFrame
      title="Log in"
      intro={
        <>
          New here?{' '}
          <Link to="/register" className="text-teal font-semibold underline">
            Create an account
          </Link>
        </>
      }
    >
      {expired && (
        <p role="status" className="bg-amber-soft text-amber mb-5 rounded-md px-4 py-3">
          Your session ended. Please log in again.
        </p>
      )}
      <form onSubmit={submit} noValidate className="panel space-y-5 p-6">
        <FormError message={errors.root?.message} />
        <Input
          label="University email"
          type="email"
          autoComplete="username"
          error={errors.email?.message}
          {...form.register('email')}
        />
        <Input
          label="Password"
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...form.register('password')}
        />
        <Button type="submit" busy={isSubmitting} className="w-full">
          Log in
        </Button>
      </form>
    </AuthFrame>
  )
}

const roles = [
  {
    role: 'passenger',
    icon: Search,
    title: 'I need a ride',
    text: 'Search rides and request seats.',
  },
  { role: 'driver', icon: Car, title: 'I have a car', text: 'Publish rides and fill empty seats.' },
] as const

export function RoleSelection() {
  const { user } = useAuth()
  if (user) return <Navigate to={homeFor(user)} replace />
  return (
    <AuthFrame title="How will you use SafeRide?" intro="Each account has one role.">
      <ul className="space-y-3">
        {roles.map((option) => (
          <li key={option.role}>
            <Link
              to={`/register/${option.role}`}
              className="panel hover:border-teal group flex items-center gap-4 p-5 transition-colors"
            >
              <span className="bg-teal-soft text-teal grid size-12 place-items-center rounded-md">
                <option.icon aria-hidden />
              </span>
              <span className="flex-1">
                <span className="font-display block text-lg font-bold">{option.title}</span>
                <span className="text-muted">{option.text}</span>
              </span>
              <ChevronRight
                className="text-muted transition-transform group-hover:translate-x-1"
                aria-hidden
              />
            </Link>
          </li>
        ))}
      </ul>
    </AuthFrame>
  )
}

// Quick feedback only. The Python domain model is the authority and re-checks everything.
const registerSchema = z
  .object({
    full_name: z.string().trim().min(3, 'Enter your full name.'),
    email: z.email('Enter a valid email address.'),
    student_id: z.string().trim().min(4, 'Enter your student ID.'),
    phone: z.string().trim().min(11, 'Enter a mobile number such as 0300 1234567.'),
    password: z
      .string()
      .min(8, 'Use at least 8 characters.')
      .regex(/[A-Za-z]/, 'Include at least one letter.')
      .regex(/\d/, 'Include at least one number.'),
    confirm: z.string(),
  })
  .refine((values) => values.password === values.confirm, {
    path: ['confirm'],
    message: 'Passwords do not match.',
  })

export function Register() {
  const { role } = useParams()
  const { user, register: createAccount } = useAuth()
  const navigate = useNavigate()
  const form = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) })
  const { errors, isSubmitting } = form.formState

  if (user) return <Navigate to={homeFor(user)} replace />
  if (role !== 'driver' && role !== 'passenger') return <Navigate to="/register" replace />

  const submit = form.handleSubmit(async ({ confirm: _, ...values }) => {
    try {
      navigate(homeFor(await createAccount({ ...values, role })), { replace: true })
    } catch (error) {
      applyServerError(form, error)
    }
  })

  return (
    <AuthFrame
      title={role === 'driver' ? 'Create a driver account' : 'Create a passenger account'}
      intro={
        <>
          Not right?{' '}
          <Link to="/register" className="text-teal font-semibold underline">
            Change role
          </Link>
        </>
      }
    >
      <form onSubmit={submit} noValidate className="panel space-y-5 p-6">
        <FormError message={errors.root?.message} />
        <Input label="Full name" autoComplete="name" error={errors.full_name?.message} {...form.register('full_name')} />
        <Input
          label="University email"
          type="email"
          autoComplete="email"
          hint="An address ending in .edu, .edu.pk or .ac.uk, for example."
          error={errors.email?.message}
          {...form.register('email')}
        />
        <div className="grid gap-5 sm:grid-cols-2">
          <Input label="Student ID" error={errors.student_id?.message} {...form.register('student_id')} />
          <Input
            label="Mobile number"
            type="tel"
            autoComplete="tel"
            placeholder="0300 1234567"
            error={errors.phone?.message}
            {...form.register('phone')}
          />
        </div>
        <Input
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="8 or more characters, with a letter and a number."
          error={errors.password?.message}
          {...form.register('password')}
        />
        <Input
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          error={errors.confirm?.message}
          {...form.register('confirm')}
        />
        <Button type="submit" busy={isSubmitting} className="w-full">
          Create account
        </Button>
      </form>
    </AuthFrame>
  )
}
