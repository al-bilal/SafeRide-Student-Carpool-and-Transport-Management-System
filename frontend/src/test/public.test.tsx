import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { signedOut, session, driverDashboard } from './fixtures'
import { mockApi, renderApp } from './render'

const anonymous = { 'GET /auth/me': signedOut }

describe('public pages', () => {
  it('renders the landing page and navigates to role selection', async () => {
    mockApi(anonymous)
    const user = renderApp('/')
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('empty seats')
    await user.click(screen.getAllByRole('link', { name: 'Create account' })[0])
    expect(await screen.findByRole('link', { name: /I have a car/ })).toHaveAttribute(
      'href',
      '/register/driver',
    )
  })

  it('shows a not-found page for unknown addresses', async () => {
    mockApi(anonymous)
    renderApp('/nowhere')
    expect(await screen.findByText('This page does not exist')).toBeInTheDocument()
  })

  it('validates the registration form before calling the server', async () => {
    const calls = mockApi(anonymous)
    const user = renderApp('/register/driver')
    await user.click(await screen.findByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Enter your full name.')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Password'), 'Password123')
    await user.type(screen.getByLabelText('Confirm password'), 'Different123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(screen.getByLabelText('Full name')).toHaveAttribute('aria-invalid', 'true')
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
  })

  it('shows a server field error beside the field', async () => {
    mockApi({
      ...anonymous,
      'POST /auth/register': {
        status: 409,
        body: { error: { code: 'duplicate', message: 'Email already used.', field: 'email' } },
      },
    })
    const user = renderApp('/register/passenger')
    await user.type(await screen.findByLabelText('Full name'), 'Sara Khan')
    await user.type(screen.getByLabelText('University email'), 'sara@uol.edu.pk')
    await user.type(screen.getByLabelText('Student ID'), 'UOL-123')
    await user.type(screen.getByLabelText('Mobile number'), '03001234567')
    await user.type(screen.getByLabelText('Password'), 'Password123')
    await user.type(screen.getByLabelText('Confirm password'), 'Password123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Email already used.')).toBeInTheDocument()
    expect(screen.getByLabelText('University email')).toHaveAttribute('aria-invalid', 'true')
  })
})

describe('authentication state', () => {
  it('reports wrong credentials, then signs in to the role dashboard', async () => {
    let attempts = 0
    const calls = mockApi({
      ...anonymous,
      'POST /auth/login': () =>
        ++attempts === 1
          ? { status: 401, body: { error: { message: 'Email or password is incorrect.' } } }
          : { body: session('driver') },
      'GET /dashboard': { body: driverDashboard },
    })
    const user = renderApp('/login')
    await user.type(await screen.findByLabelText('University email'), 'ali@uol.edu.pk')
    await user.type(screen.getByLabelText('Password'), 'wrong')
    await user.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is incorrect.')
    await user.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('heading', { name: 'Hello, Ali' })).toBeInTheDocument()
    expect(calls.every((c) => c.headers['X-SafeRide-Client'] === 'web')).toBe(true)
  })

  it('sends signed-out visitors of a protected page to log in', async () => {
    mockApi(anonymous)
    renderApp('/driver/rides')
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  })

  it('keeps each role in its own area', async () => {
    mockApi({ 'GET /auth/me': { body: session('passenger') }, 'GET /dashboard': 'pending' })
    renderApp('/driver/vehicles')
    expect(await screen.findByRole('heading', { name: 'Where to, Sara?' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Vehicles' })).not.toBeInTheDocument()
  })

  it('returns to log in when the session expires mid-use', async () => {
    mockApi({ 'GET /auth/me': { body: session('driver') }, 'GET /dashboard': signedOut })
    renderApp('/driver')
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('session ended'))
  })
})
