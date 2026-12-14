import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { vi } from 'vitest'

import { App } from '../App'
import { ToastProvider } from '../components/overlays'
import { AuthProvider } from '../hooks/useAuth'

type Reply = { status?: number; body?: unknown } | 'pending'
export type Routes = Record<string, Reply | ((body: unknown) => Reply)>

/** Replace fetch with a table keyed by "METHOD /path" and record every call. */
export function mockApi(routes: Routes) {
  const calls: { key: string; body: unknown; headers: Record<string, string> }[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit) => {
      const key = `${init.method} ${url.replace(/^\/api/, '')}`
      const body = init.body ? JSON.parse(init.body as string) : undefined
      calls.push({ key, body, headers: init.headers as Record<string, string> })
      let reply = routes[key] ?? {
        status: 404,
        body: { error: { code: 'not_found', message: `No mock for ${key}` } },
      }
      if (typeof reply === 'function') reply = reply(body)
      if (reply === 'pending') return new Promise<Response>(() => {})
      const status = reply.status ?? 200
      return new Response(status === 204 ? null : JSON.stringify(reply.body), { status })
    }),
  )
  return calls
}

export function renderApp(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <AuthProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
