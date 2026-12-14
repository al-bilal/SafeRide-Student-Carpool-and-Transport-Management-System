import * as Dropdown from '@radix-ui/react-dropdown-menu'
import * as Dialog from '@radix-ui/react-dialog'
import clsx from 'clsx'
import {
  Bell,
  CalendarClock,
  Car,
  ChevronDown,
  History,
  Inbox,
  LayoutDashboard,
  ListChecks,
  LogOut,
  MoreHorizontal,
  PlusCircle,
  ReceiptText,
  Route,
  Search,
  Ticket,
  UserRound,
  Users,
  X,
  type LucideIcon,
} from 'lucide-react'
import { motion } from 'motion/react'
import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router'

import { Logo } from '../components/Logo'
import { useAuth } from '../hooks/useAuth'
import { useToast } from '../hooks/useToast'
import type { Role } from '../types/api'
import { PageTransition } from './PageTransition'

interface Item {
  to: string
  label: string
  icon: LucideIcon
  short?: string
}

const driverItems: Item[] = [
  { to: '/driver', label: 'Dashboard', icon: LayoutDashboard, short: 'Home' },
  { to: '/driver/rides', label: 'My rides', icon: Route, short: 'Rides' },
  { to: '/driver/rides/new', label: 'Publish a ride', icon: PlusCircle, short: 'Publish' },
  { to: '/driver/requests', label: 'Booking requests', icon: Inbox, short: 'Requests' },
  { to: '/driver/passengers', label: 'Confirmed passengers', icon: Users },
  { to: '/driver/upcoming', label: 'Upcoming trips', icon: CalendarClock },
  { to: '/driver/history', label: 'Ride history', icon: History },
  { to: '/driver/expenses', label: 'Expenses', icon: ReceiptText },
  { to: '/driver/vehicles', label: 'Vehicles', icon: Car },
]

const passengerItems: Item[] = [
  { to: '/passenger', label: 'Dashboard', icon: LayoutDashboard, short: 'Home' },
  { to: '/passenger/find', label: 'Find rides', icon: Search, short: 'Find' },
  { to: '/passenger/bookings', label: 'My bookings', icon: Ticket, short: 'Bookings' },
  { to: '/passenger/upcoming', label: 'Upcoming trips', icon: CalendarClock, short: 'Trips' },
  { to: '/passenger/history', label: 'Ride history', icon: ListChecks },
  { to: '/passenger/expenses', label: 'Expense history', icon: ReceiptText },
]

/** Exactly one entry is current: the longest path that contains the current page. */
function activePath(items: Item[], pathname: string): string | undefined {
  // Search results and ride pages belong to "Find rides" for passengers.
  const path = pathname.replace(/^\/passenger\/(results|rides).*/, '/passenger/find')
  return items
    .map((item) => item.to)
    .filter((to) => path === to || path.startsWith(`${to}/`))
    .sort((a, b) => b.length - a.length)[0]
}

function SideLink({ item, current }: { item: Item; current: boolean }) {
  return (
    <Link
      to={item.to}
      aria-current={current ? 'page' : undefined}
      className={clsx(
        'relative flex items-center gap-3 rounded-md px-3 py-2.5 font-semibold',
        current ? 'text-white' : 'text-white/70 hover:bg-white/5 hover:text-white',
      )}
    >
      {current && (
        <motion.span
          layoutId="nav-marker"
          className="absolute inset-0 rounded-md bg-white/10"
          transition={{ duration: 0.22 }}
        />
      )}
      <item.icon className={clsx('relative size-5', current && 'text-mint')} aria-hidden />
      <span className="relative">{item.label}</span>
    </Link>
  )
}

export function AppLayout({ role }: { role: Role }) {
  const { user, unread, logout } = useAuth()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const toast = useToast()
  const [moreAt, setMoreAt] = useState<string | null>(null)
  const items = role === 'driver' ? driverItems : passengerItems
  const current = activePath(items, pathname)
  const tabs = items.filter((item) => item.short)

  async function signOut() {
    try {
      navigate('/', { replace: true })
      await logout()
      toast.success('You have been logged out.')
    } catch (error) {
      toast.error(error)
    }
  }

  return (
    <div className="min-h-dvh lg:pl-64">
      <a
        href="#content"
        className="bg-surface sr-only z-50 rounded p-3 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Skip to content
      </a>
      <aside className="bg-navy fixed inset-y-0 left-0 hidden w-64 flex-col overflow-y-auto px-3 py-5 lg:flex">
        <Link to={`/${role}`} className="px-3" aria-label="SafeRide dashboard">
          <Logo inverse />
        </Link>
        <nav aria-label="Sections" className="mt-7 space-y-0.5">
          {items.map((item) => (
            <SideLink key={item.to} item={item} current={item.to === current} />
          ))}
        </nav>
      </aside>

      <header className="border-line bg-surface sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b px-4 sm:px-8">
        <Link to={`/${role}`} className="lg:hidden" aria-label="SafeRide dashboard">
          <Logo />
        </Link>
        <p className="text-muted hidden font-semibold lg:block">
          {role === 'driver' ? 'Driver account' : 'Passenger account'}
        </p>
        <div className="flex items-center gap-1">
          <Link
            to={`/${role}/notifications`}
            className="hover:bg-paper relative rounded-md p-2.5"
            aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
          >
            <Bell className="size-5" aria-hidden />
            {unread > 0 && (
              <span className="bg-teal tnum absolute top-0.5 right-0.5 min-w-4 rounded-full px-1 text-center text-xs font-bold text-white">
                {unread > 9 ? '9+' : unread}
              </span>
            )}
          </Link>
          <Dropdown.Root>
            <Dropdown.Trigger
              className="hover:bg-paper flex items-center gap-2 rounded-md py-1.5 pr-1 pl-1.5"
              aria-label="Profile menu"
            >
              <span className="bg-navy font-display grid size-8 place-items-center rounded-full text-sm font-bold text-white">
                {user?.full_name
                  .split(' ')
                  .slice(0, 2)
                  .map((part) => part[0])
                  .join('')
                  .toUpperCase()}
              </span>
              <span className="hidden max-w-40 truncate font-semibold sm:block">
                {user?.full_name}
              </span>
              <ChevronDown className="text-muted size-4" aria-hidden />
            </Dropdown.Trigger>
            <Dropdown.Portal>
              <Dropdown.Content
                align="end"
                sideOffset={6}
                className="panel shadow-pop z-50 w-56 p-1.5"
              >
                <Dropdown.Label className="text-muted truncate px-3 py-2 text-sm">
                  {user?.email}
                </Dropdown.Label>
                <Dropdown.Item asChild>
                  <Link
                    to={`/${role}/profile`}
                    className="data-highlighted:bg-teal-soft flex items-center gap-2 rounded px-3 py-2 outline-none"
                  >
                    <UserRound className="size-4" aria-hidden /> Profile
                  </Link>
                </Dropdown.Item>
                <Dropdown.Item
                  onSelect={() => void signOut()}
                  className="data-highlighted:bg-teal-soft flex items-center gap-2 rounded px-3 py-2 outline-none"
                >
                  <LogOut className="size-4" aria-hidden /> Log out
                </Dropdown.Item>
              </Dropdown.Content>
            </Dropdown.Portal>
          </Dropdown.Root>
        </div>
      </header>

      <main id="content" className="mx-auto max-w-5xl px-4 pt-7 pb-28 sm:px-8 lg:pb-12">
        <PageTransition>
          <Outlet />
        </PageTransition>
      </main>

      <nav
        aria-label="Sections"
        className="border-line bg-surface fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t pb-[env(safe-area-inset-bottom)] lg:hidden"
      >
        {tabs.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end
            aria-current={item.to === current ? 'page' : undefined}
            className={clsx(
              'flex flex-col items-center gap-0.5 py-2 text-xs font-semibold',
              item.to === current ? 'text-teal' : 'text-muted',
            )}
          >
            <item.icon className="size-5" aria-hidden />
            {item.short}
          </NavLink>
        ))}
        <Dialog.Root
          open={moreAt === pathname}
          onOpenChange={(open) => setMoreAt(open ? pathname : null)}
        >
          <Dialog.Trigger className="text-muted flex flex-col items-center gap-0.5 py-2 text-xs font-semibold">
            <MoreHorizontal className="size-5" aria-hidden />
            More
          </Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Overlay className="bg-navy/55 fixed inset-0 z-40" />
            <Dialog.Content
              aria-describedby={undefined}
              className="bg-navy fixed inset-x-0 bottom-0 z-50 max-h-[85dvh] overflow-y-auto rounded-t-xl p-3 pb-6"
            >
              <motion.div initial={{ y: 24, opacity: 0 }} animate={{ y: 0, opacity: 1 }}>
                <div className="flex items-center justify-between px-3 py-1 text-white">
                  <Dialog.Title className="font-display font-bold">All sections</Dialog.Title>
                  <Dialog.Close aria-label="Close" className="p-1">
                    <X className="size-5" />
                  </Dialog.Close>
                </div>
                <div className="mt-2 grid sm:grid-cols-2">
                  {items.map((item) => (
                    <SideLink key={item.to} item={item} current={item.to === current} />
                  ))}
                </div>
              </motion.div>
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      </nav>
    </div>
  )
}
