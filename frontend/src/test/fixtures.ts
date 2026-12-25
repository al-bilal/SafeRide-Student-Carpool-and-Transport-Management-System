import type { Booking, Dashboard, Ride, Session } from '../types/api'

export const session = (role: 'driver' | 'passenger'): Session => ({
  user: {
    id: 'USR-1',
    role,
    full_name: role === 'driver' ? 'Ali Raza' : 'Sara Khan',
    email: 'student@uol.edu.pk',
    student_id: 'UOL-1',
    phone: '03001234567',
    created_at: '2026-03-01T09:00:00',
  },
  unread_notifications: 2,
})

export const signedOut = {
  status: 401,
  body: { error: { code: 'authentication_error', message: 'Please sign in to continue.' } },
}

export const ride: Ride = {
  id: 'RID-1',
  departure: 'Johar Town',
  destination: 'University of Lahore',
  travel_date: '2030-05-20',
  departure_time: '07:45',
  status: 'scheduled',
  seats_offered: 3,
  available_seats: 2,
  booked_seats: 1,
  fuel_expense: '1200.00',
  notes: '',
  departed: false,
  vehicle: {
    id: 'VEH-1',
    make: 'Toyota',
    model: 'Corolla',
    registration_number: 'LEA-1234',
    color: 'White',
    vehicle_type: 'sedan',
    seating_capacity: 5,
    display_name: 'White Toyota Corolla',
  },
  driver: { full_name: 'Ali Raza', student_id: 'UOL-9', phone: null },
  expense: {
    total: '1200.00',
    participants: 2,
    passenger_seats: 1,
    seat_share: '600.00',
    driver_share: '600.00',
    passengers_total: '600.00',
  },
  my_booking: null,
  requests: [],
  quotes: { '1': '400.00', '2': '600.00' },
}

export const pendingBooking: Booking = {
  id: 'BKG-1',
  status: 'pending',
  seats: 1,
  expense_share: '400.00',
  created_at: '2030-05-01T09:00:00',
  departed: false,
  can_cancel: false,
  ride,
  driver: ride.driver,
  passenger: { full_name: 'Usman Tariq', student_id: 'UCP-2', phone: '03459988776' },
  vehicle: ride.vehicle,
}

export const driverDashboard: Dashboard = {
  role: 'driver',
  counts: {
    total_rides: 6,
    upcoming_rides: 4,
    completed_rides: 2,
    available_seats: 12,
    pending_requests: 1,
    confirmed_passengers: 1,
    vehicles: 1,
  },
  money: { fuel_total: '6950.00', recovered: '1950.00', own_share_upcoming: '4050.00' },
  recent_activity: [],
  next_ride: ride,
  pending: [pendingBooking],
  upcoming: [],
  needs_completion: [],
}
