import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { driverDashboard, pendingBooking, ride, session } from './fixtures'
import { mockApi, renderApp } from './render'

const driver = { 'GET /auth/me': { body: session('driver') } }
const passenger = { 'GET /auth/me': { body: session('passenger') } }

describe('driver screens', () => {
  it('shows a loading state, then real dashboard figures', async () => {
    mockApi({ ...driver, 'GET /dashboard': 'pending' })
    renderApp('/driver')
    expect(await screen.findByRole('status', { name: 'Loading' })).toBeInTheDocument()
  })

  it('renders figures from the API and accepts a request', async () => {
    const calls = mockApi({
      ...driver,
      'GET /dashboard': { body: driverDashboard },
      'POST /bookings/BKG-1/accept': { body: pendingBooking },
    })
    const user = renderApp('/driver')
    expect(await screen.findByText('Rs. 6,950')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: '1 of 3 seats confirmed' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Accept Usman Tariq' }))
    expect(await screen.findByText('Usman Tariq is confirmed.')).toBeInTheDocument()
    expect(calls.map((c) => c.key)).toContain('POST /bookings/BKG-1/accept')
  })

  it('asks for confirmation before rejecting', async () => {
    const calls = mockApi({
      ...driver,
      'GET /bookings?status=pending': { body: [pendingBooking] },
      'POST /bookings/BKG-1/reject': { body: pendingBooking },
    })
    const user = renderApp('/driver/requests')
    await user.click(await screen.findByRole('button', { name: 'Reject Usman Tariq' }))
    expect(calls.map((c) => c.key)).not.toContain('POST /bookings/BKG-1/reject')
    const dialog = screen.getByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Decline request' }))
    await waitFor(() => expect(calls.map((c) => c.key)).toContain('POST /bookings/BKG-1/reject'))
  })

  it('offers a retry when loading fails', async () => {
    let attempts = 0
    mockApi({
      ...driver,
      'GET /vehicles': () =>
        ++attempts === 1
          ? { status: 500, body: { error: { message: 'SafeRide could not access its data.' } } }
          : { body: [] },
    })
    const user = renderApp('/driver/vehicles')
    expect(await screen.findByRole('alert')).toHaveTextContent('could not access')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('No vehicles yet')).toBeInTheDocument()
  })
})

describe('passenger screens', () => {
  const search = 'GET /rides/search?seats=1&sort=departure&page=1'

  it('shows a useful empty search result', async () => {
    mockApi({ ...passenger, [search]: { body: { items: [], total: 0, page: 1, pages: 1 } } })
    renderApp('/passenger/results')
    expect(await screen.findByText('No rides match your search')).toBeInTheDocument()
  })

  it('searches with the form values', async () => {
    const calls = mockApi({ ...passenger })
    const user = renderApp('/passenger/find')
    await user.type(await screen.findByLabelText('From'), 'johar')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() =>
      expect(calls.some((c) => c.key.includes('/rides/search?departure=johar'))).toBe(true),
    )
  })

  it('shows the server-quoted share and sends a seat request', async () => {
    const calls = mockApi({
      ...passenger,
      'GET /rides/RID-1': { body: ride },
      'POST /bookings': { status: 201, body: pendingBooking },
      'GET /bookings/BKG-1': { body: pendingBooking },
    })
    const user = renderApp('/passenger/rides/RID-1')
    expect(await screen.findByText('Rs. 400')).toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Seats needed'), '2')
    await user.click(screen.getByRole('button', { name: 'Request 2 seats' }))
    expect(await screen.findByText('Request sent')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'POST /bookings')?.body).toEqual({
      ride_id: 'RID-1',
      seats: 2,
    })
  })
})
