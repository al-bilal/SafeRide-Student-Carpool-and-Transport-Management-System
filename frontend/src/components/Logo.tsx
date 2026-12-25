import clsx from 'clsx'

export function Logo({ inverse }: { inverse?: boolean }) {
  return (
    <span
      className={clsx(
        'font-display inline-flex items-center gap-2 text-xl font-extrabold',
        inverse ? 'text-white' : 'text-navy',
      )}
    >
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden>
        <rect width="32" height="32" rx="7" fill={inverse ? '#163a5c' : '#0b1f33'} />
        <path
          d="M10 9v7c0 3 2 5 6 5s6 2 6 4"
          fill="none"
          stroke="#2dd4bf"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <circle cx="10" cy="8" r="3" fill="#fff" />
        <circle cx="22" cy="25" r="3" fill="#2dd4bf" />
      </svg>
      SafeRide
    </span>
  )
}
