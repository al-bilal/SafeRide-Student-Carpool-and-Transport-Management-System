import clsx from 'clsx'
import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'

import { Logo } from '../components/Logo'
import { ButtonLink } from '../components/ui'
import { homeFor, useAuth } from '../hooks/useAuth'
import { PageTransition } from './PageTransition'

const links = [
  { to: '/how-it-works', label: 'How it works' },
  { to: '/about', label: 'About' },
]

export function PublicLayout() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  const [openAt, setOpenAt] = useState<string | null>(null)
  const open = openAt === pathname

  const nav = links.map((link) => (
    <NavLink
      key={link.to}
      to={link.to}
      className={({ isActive }) =>
        clsx('rounded px-2 py-2 font-semibold', isActive ? 'text-teal' : 'hover:text-teal')
      }
    >
      {link.label}
    </NavLink>
  ))
  const account = user ? (
    <ButtonLink to={homeFor(user)}>Open dashboard</ButtonLink>
  ) : (
    <>
      <ButtonLink to="/login" variant="secondary">
        Log in
      </ButtonLink>
      <ButtonLink to="/register">Create account</ButtonLink>
    </>
  )

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="border-line bg-paper/95 sticky top-0 z-30 border-b backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" aria-label="SafeRide home">
            <Logo />
          </Link>
          <nav aria-label="Main" className="hidden items-center gap-4 md:flex">
            {nav}
            <span className="flex gap-2 pl-3">{account}</span>
          </nav>
          <button
            className="p-2 md:hidden"
            aria-expanded={open}
            aria-label={open ? 'Close menu' : 'Open menu'}
            onClick={() => setOpenAt(open ? null : pathname)}
          >
            {open ? <X /> : <Menu />}
          </button>
        </div>
        {open && (
          <nav aria-label="Main" className="border-line flex flex-col gap-2 border-t p-4 md:hidden">
            {nav}
            {account}
          </nav>
        )}
      </header>
      <main className="flex-1">
        <PageTransition>
          <Outlet />
        </PageTransition>
      </main>
      <footer className="bg-navy text-white/75">
        <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-4 py-8 text-sm sm:px-6">
          <p>SafeRide: a university Object-Oriented Programming project from Lahore.</p>
          <p>Fuel figures are estimates. No payments are processed.</p>
        </div>
      </footer>
    </div>
  )
}
