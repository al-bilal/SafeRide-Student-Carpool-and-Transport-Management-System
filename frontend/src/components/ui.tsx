import clsx from 'clsx'
import { AlertCircle, Loader2, RotateCw, type LucideIcon } from 'lucide-react'
import { motion } from 'motion/react'
import {
  useId,
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
  type Ref,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react'
import { Link, type LinkProps } from 'react-router'

import type { BookingStatus, RideStatus } from '../types/api'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'inverse'

const variants: Record<Variant, string> = {
  primary: 'bg-teal text-white hover:bg-teal-dark border-teal hover:border-teal-dark',
  secondary: 'bg-surface text-ink border-line-strong hover:border-ink',
  ghost: 'border-transparent text-teal hover:bg-teal-soft',
  danger: 'bg-surface text-danger border-line-strong hover:border-danger hover:bg-danger-soft',
  inverse: 'bg-white text-navy border-white hover:bg-teal-soft',
}

export function buttonClass(variant: Variant = 'primary', small = false): string {
  return clsx(
    'inline-flex items-center justify-center gap-2 rounded-md border font-semibold',
    'transition-[background-color,border-color,transform] active:translate-y-px',
    'disabled:cursor-not-allowed disabled:opacity-55',
    small ? 'min-h-9 px-3 text-[0.95rem]' : 'min-h-11 px-4',
    variants[variant],
  )
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  small?: boolean
  busy?: boolean
}

export function Button({ variant, small, busy, children, className, ...props }: ButtonProps) {
  return (
    <button
      type="button"
      {...props}
      disabled={props.disabled || busy}
      className={clsx(buttonClass(variant, small), className)}
    >
      {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  )
}

export function ButtonLink({
  variant,
  small,
  className,
  ...props
}: LinkProps & { variant?: Variant; small?: boolean }) {
  return <Link {...props} className={clsx(buttonClass(variant, small), className)} />
}

interface FieldProps {
  label: string
  error?: string
  hint?: string
  children: (ids: { id: string; 'aria-invalid': boolean; 'aria-describedby'?: string }) => ReactNode
}

export function Field({ label, error, hint, children }: FieldProps) {
  const id = useId()
  const note = error || hint ? `${id}-note` : undefined
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block font-semibold">
        {label}
      </label>
      {children({ id, 'aria-invalid': Boolean(error), 'aria-describedby': note })}
      {note && (
        <p id={note} className={clsx('mt-1 text-sm', error ? 'text-danger' : 'text-muted')}>
          {error ?? hint}
        </p>
      )}
    </div>
  )
}

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string
  error?: string
  hint?: string
  ref?: Ref<HTMLInputElement>
}

export function Input({ label, error, hint, className, ...props }: InputProps) {
  return (
    <Field label={label} error={error} hint={hint}>
      {(ids) => <input {...props} {...ids} className={clsx('control', className)} />}
    </Field>
  )
}

export function Select({
  label,
  error,
  hint,
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & {
  label: string
  error?: string
  hint?: string
  ref?: Ref<HTMLSelectElement>
}) {
  return (
    <Field label={label} error={error} hint={hint}>
      {(ids) => (
        <select {...props} {...ids} className="control">
          {children}
        </select>
      )}
    </Field>
  )
}

export function Textarea({
  label,
  error,
  hint,
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string
  error?: string
  hint?: string
  ref?: Ref<HTMLTextAreaElement>
}) {
  return (
    <Field label={label} error={error} hint={hint}>
      {(ids) => <textarea rows={3} {...props} {...ids} className="control resize-y" />}
    </Field>
  )
}

const statusStyles: Record<string, string> = {
  pending: 'bg-amber-soft text-amber',
  accepted: 'bg-success-soft text-success',
  scheduled: 'bg-teal-soft text-teal-dark',
  completed: 'bg-paper text-muted ring-1 ring-line-strong ring-inset',
  rejected: 'bg-danger-soft text-danger',
  cancelled: 'bg-danger-soft text-danger',
  full: 'bg-amber-soft text-amber',
  departed: 'bg-amber-soft text-amber',
}

export function Badge({ status }: { status: BookingStatus | RideStatus | 'full' | 'departed' }) {
  const label = status === 'departed' ? 'Awaiting completion' : status
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded px-2 py-0.5 text-sm font-semibold whitespace-nowrap',
        statusStyles[status],
      )}
    >
      {label.charAt(0).toUpperCase() + label.slice(1)}
    </span>
  )
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string
  description?: ReactNode
  actions?: ReactNode
}) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="text-[1.75rem] leading-tight font-bold sm:text-3xl">{title}</h1>
        {description && <p className="text-muted mt-1.5">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </header>
  )
}

export function SectionTitle({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="text-lg font-bold">{children}</h2>
      {action}
    </div>
  )
}

export function EmptyState({
  icon: Icon,
  title,
  children,
  action,
}: {
  icon: LucideIcon
  title: string
  children?: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="border-line-strong rounded-lg border border-dashed px-6 py-12 text-center">
      <Icon className="text-teal mx-auto size-8" strokeWidth={1.6} aria-hidden />
      <h3 className="mt-3 text-lg font-bold">{title}</h3>
      {children && <p className="text-muted mx-auto mt-1 max-w-md">{children}</p>}
      {action && <div className="mt-5 flex justify-center gap-2">{action}</div>}
    </div>
  )
}

export function ErrorState({ error, retry }: { error: Error; retry?: () => void }) {
  return (
    <div role="alert" className="border-danger/30 bg-danger-soft rounded-lg border p-5">
      <p className="text-danger flex items-center gap-2 font-semibold">
        <AlertCircle className="size-5 shrink-0" aria-hidden />
        {error.message}
      </p>
      {retry && (
        <Button variant="secondary" small className="mt-3" onClick={retry}>
          <RotateCw className="size-4" aria-hidden /> Try again
        </Button>
      )}
    </div>
  )
}

export function Loading({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-3">
      {Array.from({ length: rows }, (_, index) => (
        <motion.div
          key={index}
          className="bg-line/70 h-20 rounded-lg"
          animate={{ opacity: [0.45, 1, 0.45] }}
          transition={{ duration: 1.4, repeat: Infinity, delay: index * 0.12 }}
        />
      ))}
      <span className="sr-only">Loading</span>
    </div>
  )
}

/** Renders loading, error or data for one query, so no page can forget a state. */
export function Loaded<T>({
  query,
  rows,
  children,
}: {
  query: { data: T | undefined; error: Error | null; refetch: () => unknown }
  rows?: number
  children: (data: T) => ReactNode
}) {
  if (query.data !== undefined) return <>{children(query.data)}</>
  if (query.error) return <ErrorState error={query.error} retry={() => void query.refetch()} />
  return <Loading rows={rows} />
}

/** A single ruled strip of figures; deliberately not a grid of separate cards. */
export function Figures({ items }: { items: { label: string; value: ReactNode }[] }) {
  return (
    <dl className="panel divide-line grid grid-cols-2 overflow-hidden sm:flex sm:divide-x">
      {items.map((item) => (
        <div key={item.label} className="border-line border-b px-4 py-3 max-sm:last:odd:col-span-2 sm:flex-1 sm:border-b-0">
          <dt className="text-muted text-sm">{item.label}</dt>
          <dd className="tnum font-display text-2xl font-bold">{item.value}</dd>
        </div>
      ))}
    </dl>
  )
}
