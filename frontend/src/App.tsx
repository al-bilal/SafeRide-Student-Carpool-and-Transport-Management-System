import { Compass } from 'lucide-react'
import { useEffect } from 'react'
import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router'

import { ButtonLink, EmptyState, Loading } from './components/ui'
import { homeFor, useAuth } from './hooks/useAuth'
import { AppLayout } from './layouts/AppLayout'
import { PublicLayout } from './layouts/PublicLayout'
import { DriverDashboard } from './pages/driver/Dashboard'
import { Passengers, Requests } from './pages/driver/Requests'
import { EditRide, PublishRide } from './pages/driver/RideForm'
import { DriverHistory, DriverRideDetails, DriverUpcoming, MyRides } from './pages/driver/Rides'
import { AddVehicle, EditVehicle, Vehicles } from './pages/driver/Vehicles'
import { BookingConfirmation, MyBookings, PassengerHistory, PassengerUpcoming } from './pages/passenger/Bookings'
import { PassengerDashboard } from './pages/passenger/Dashboard'
import { FindRides, SearchResults } from './pages/passenger/Find'
import { PassengerRideDetails } from './pages/passenger/RideDetails'
import { About, HowItWorks } from './pages/public/Info'
import { Landing } from './pages/public/Landing'
import { Login, Register, RoleSelection } from './pages/public/Auth'
import { Notifications, Profile } from './pages/shared/Account'
import { Expenses } from './pages/shared/Expenses'
import type { Role } from './types/api'

/** Keeps pages for one role. The API enforces the same rule independently. */
function RequireRole({ role }: { role: Role }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <div className="mx-auto max-w-3xl p-8"><Loading /></div>
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  if (user.role !== role) return <Navigate to={homeFor(user)} replace />
  return <Outlet />
}

function NotFound() {
  const { user } = useAuth()
  return (
    <main className="mx-auto max-w-lg px-4 py-20">
      <EmptyState
        icon={Compass}
        title="This page does not exist"
        action={<ButtonLink to={user ? homeFor(user) : '/'}>Go back home</ButtonLink>}
      >
        The address may be mistyped, or the page has moved.
      </EmptyState>
    </main>
  )
}

const titles: [RegExp, string][] = [
  [/^\/$/, 'Student carpooling'],
  [/login/, 'Log in'],
  [/register/, 'Create account'],
  [/about/, 'About'],
  [/how-it-works/, 'How it works'],
  [/requests/, 'Booking requests'],
  [/passengers/, 'Passengers'],
  [/vehicles/, 'Vehicles'],
  [/bookings/, 'Bookings'],
  [/upcoming/, 'Upcoming trips'],
  [/history/, 'History'],
  [/expenses/, 'Expenses'],
  [/profile/, 'Profile'],
  [/notifications/, 'Notifications'],
  [/find|results/, 'Find rides'],
  [/rides/, 'Rides'],
  [/^\/(driver|passenger)$/, 'Dashboard'],
]

export function App() {
  const { pathname } = useLocation()
  const { loading, user } = useAuth()

  useEffect(() => {
    const title = titles.find(([pattern]) => pattern.test(pathname))?.[1]
    document.title = title ? `${title} | SafeRide` : 'SafeRide'
    window.scrollTo(0, 0)
  }, [pathname])

  if (loading && !user) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        <Loading />
      </div>
    )
  }

  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<Landing />} />
        <Route path="about" element={<About />} />
        <Route path="how-it-works" element={<HowItWorks />} />
        <Route path="login" element={<Login />} />
        <Route path="register" element={<RoleSelection />} />
        <Route path="register/:role" element={<Register />} />
      </Route>

      <Route path="driver" element={<RequireRole role="driver" />}>
        <Route element={<AppLayout role="driver" />}>
          <Route index element={<DriverDashboard />} />
          <Route path="vehicles" element={<Vehicles />} />
          <Route path="vehicles/new" element={<AddVehicle />} />
          <Route path="vehicles/:id/edit" element={<EditVehicle />} />
          <Route path="rides" element={<MyRides />} />
          <Route path="rides/new" element={<PublishRide />} />
          <Route path="rides/:id" element={<DriverRideDetails />} />
          <Route path="rides/:id/edit" element={<EditRide />} />
          <Route path="requests" element={<Requests />} />
          <Route path="passengers" element={<Passengers />} />
          <Route path="upcoming" element={<DriverUpcoming />} />
          <Route path="history" element={<DriverHistory />} />
          <Route path="expenses" element={<Expenses />} />
          <Route path="profile" element={<Profile />} />
          <Route path="notifications" element={<Notifications />} />
        </Route>
      </Route>

      <Route path="passenger" element={<RequireRole role="passenger" />}>
        <Route element={<AppLayout role="passenger" />}>
          <Route index element={<PassengerDashboard />} />
          <Route path="find" element={<FindRides />} />
          <Route path="results" element={<SearchResults />} />
          <Route path="rides/:id" element={<PassengerRideDetails />} />
          <Route path="bookings" element={<MyBookings />} />
          <Route path="bookings/:id" element={<BookingConfirmation />} />
          <Route path="upcoming" element={<PassengerUpcoming />} />
          <Route path="history" element={<PassengerHistory />} />
          <Route path="expenses" element={<Expenses />} />
          <Route path="profile" element={<Profile />} />
          <Route path="notifications" element={<Notifications />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}
