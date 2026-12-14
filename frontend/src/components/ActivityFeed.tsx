import clsx from 'clsx'

import { stamp } from '../lib/format'
import type { Activity } from '../types/api'

export function ActivityFeed({ items }: { items: Activity[] }) {
  if (items.length === 0) return <p className="text-muted">Nothing has happened yet.</p>
  return (
    <ol className="border-line-strong space-y-4 border-l-2 pl-4">
      {items.map((item) => (
        <li key={item.id} className="relative">
          <span
            aria-hidden
            className={clsx(
              'absolute top-2 -left-[21px] size-2 rounded-full',
              item.read ? 'bg-line-strong' : 'bg-teal',
            )}
          />
          <p className={clsx(!item.read && 'font-semibold')}>{item.message}</p>
          <time className="text-muted text-sm" dateTime={item.created_at}>
            {stamp(item.created_at)}
          </time>
        </li>
      ))}
    </ol>
  )
}
