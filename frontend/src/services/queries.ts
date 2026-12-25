import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import type {
  Activity,
  Booking,
  Dashboard,
  ExpenseReport,
  Meta,
  Ride,
  SearchResult,
  Vehicle,
} from '../types/api'
import { api, query } from './api'

const useGet = <T>(path: string, enabled = true) =>
  useQuery({ queryKey: [path], queryFn: () => api<T>(path), enabled })

export const useMeta = () => useGet<Meta>('/meta')
export const useDashboard = () => useGet<Dashboard>('/dashboard')
export const useVehicles = () => useGet<Vehicle[]>('/vehicles')
export const useMyRides = (scope: 'all' | 'upcoming' | 'history' = 'all') =>
  useGet<Ride[]>(`/rides/mine?scope=${scope}`)
export const useRide = (id: string) => useGet<Ride>(`/rides/${id}`)
export const useBookings = (status?: string) => useGet<Booking[]>(`/bookings${query({ status })}`)
export const useBooking = (id: string) => useGet<Booking>(`/bookings/${id}`)
export const useExpenses = () => useGet<ExpenseReport>('/expenses')
export const useNotifications = () => useGet<Activity[]>('/notifications')
export const useSearch = (params: string) => useGet<SearchResult>(`/rides/search${params}`)

/**
 * Every write can change seats, shares, dashboards and notifications together,
 * so a successful mutation simply refreshes whatever is on screen.
 */
export function useAction<TInput, TOutput = unknown>(run: (input: TInput) => Promise<TOutput>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: run,
    // Not awaited: callbacks given to mutate() are dropped if their component unmounts
    // first, which a finished refetch can cause (the button that was clicked disappears).
    onSettled: () => {
      void client.invalidateQueries()
    },
  })
}
