export type Role = 'driver' | 'passenger'
export type VehicleType = 'hatchback' | 'sedan' | 'suv' | 'van'
export type RideStatus = 'scheduled' | 'completed' | 'cancelled'
export type BookingStatus = 'pending' | 'accepted' | 'rejected' | 'cancelled' | 'completed'
/** Rupee amounts arrive as decimal strings; the browser only formats them. */
export type Money = string

export interface User {
  id: string
  role: Role
  full_name: string
  email: string
  student_id: string
  phone: string
  created_at: string
}

export interface Session {
  user: User
  unread_notifications: number
}

export interface Vehicle {
  id: string
  make: string
  model: string
  registration_number: string
  color: string
  vehicle_type: VehicleType
  seating_capacity: number
  display_name: string
}

export interface Person {
  full_name: string
  student_id: string
  phone: string | null
}

export interface Expense {
  total: Money
  participants: number
  passenger_seats: number
  seat_share: Money
  driver_share: Money
  passengers_total: Money
}

export interface RideSummary {
  id: string
  departure: string
  destination: string
  travel_date: string
  departure_time: string
  status: RideStatus
  seats_offered: number
  available_seats: number
  booked_seats: number
  fuel_expense: Money
}

export interface BookingBrief {
  id: string
  status: BookingStatus
  seats: number
  expense_share: Money
}

export interface SeatRequest extends BookingBrief {
  passenger: Person
}

export interface Ride extends RideSummary {
  notes: string
  departed: boolean
  vehicle: Vehicle
  driver: Person
  expense: Expense
  my_booking: BookingBrief | null
  requests: SeatRequest[]
  quotes: Record<string, Money>
}

export interface Booking extends BookingBrief {
  created_at: string
  departed: boolean
  can_cancel: boolean
  ride: RideSummary
  driver: Person
  passenger: Person
  vehicle: Vehicle
}

export interface SearchResult {
  items: Ride[]
  total: number
  page: number
  pages: number
}

export interface Activity {
  id: string
  kind: string
  message: string
  ride_id: string | null
  read: boolean
  created_at: string
}

export interface Dashboard {
  role: Role
  counts: Record<string, number>
  money: Record<string, Money>
  recent_activity: Activity[]
  next_ride: Ride | null
  pending: Booking[]
  upcoming: Booking[]
  needs_completion: Ride[]
}

export interface ExpenseReport {
  lines: { ride: RideSummary; expense: Expense; my_share: Money; confirmed: boolean }[]
  upcoming_total: Money
  completed_total: Money
  recovered_total: Money
}

export interface Meta {
  locations: string[]
  vehicle_capacity_limits: Record<VehicleType, number>
  max_seats_per_request: number
  max_days_ahead: number
  cancellation_cutoff_minutes: number
}
