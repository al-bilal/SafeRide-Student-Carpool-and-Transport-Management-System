import { ArrowRight, Car, KeyRound, PhoneOff, Scale, Search, UserCheck } from 'lucide-react'
import { motion } from 'motion/react'
import { Link } from 'react-router'

import { Route } from '../../components/rides'
import { ButtonLink } from '../../components/ui'

/** An illustration of how a fare splits, clearly labelled as an example. */
function ExampleTicket() {
  return (
    <motion.figure
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.15, duration: 0.4 }}
      className="shadow-pop text-ink rounded-xl bg-white"
    >
      <div className="p-6">
        <figcaption className="text-muted text-sm font-semibold">Example morning ride</figcaption>
        <p className="tnum font-display mt-1 text-3xl font-bold">7:45 am</p>
        <div className="mt-4">
          <Route from="Johar Town" to="University of Lahore" large />
        </div>
      </div>
      <div className="border-line-strong tnum border-t-2 border-dashed p-6">
        <dl className="space-y-1.5">
          <div className="flex justify-between">
            <dt className="text-muted">Fuel for the trip</dt>
            <dd className="font-semibold">Rs. 1,200</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-muted">Shared by</dt>
            <dd className="font-semibold">1 driver + 2 passengers</dd>
          </div>
          <div className="text-teal flex items-baseline justify-between pt-2">
            <dt className="font-bold">Each person pays</dt>
            <dd className="font-display text-3xl font-extrabold">Rs. 400</dd>
          </div>
        </dl>
      </div>
    </motion.figure>
  )
}

const trust = [
  {
    icon: UserCheck,
    title: 'University accounts only',
    text: 'Registration needs a university email address and a student ID, each usable once.',
  },
  {
    icon: KeyRound,
    title: 'The driver decides',
    text: 'A request takes no seat until the driver accepts it. Full cars cannot be overbooked.',
  },
  {
    icon: PhoneOff,
    title: 'Numbers stay private',
    text: 'A passenger sees the driver’s mobile number only after their seat is confirmed.',
  },
  {
    icon: Scale,
    title: 'Even split',
    text: 'The fuel estimate is divided equally and recalculated whenever riders change.',
  },
]

export function Landing() {
  return (
    <>
      <section className="bg-navy text-white">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 md:grid-cols-[1.25fr_1fr] md:py-24">
          <div>
            <p className="text-mint font-semibold">Student carpooling in Lahore</p>
            <h1 className="mt-3 text-4xl leading-[1.08] font-extrabold sm:text-5xl lg:text-6xl">
              Fill the empty seats on the way to campus.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-white/75">
              Students who drive offer their spare seats. Students who need a lift request them.
              Everyone splits the fuel.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink to="/register/passenger" variant="inverse">
                <Search className="size-4" aria-hidden /> I need a ride
              </ButtonLink>
              <ButtonLink to="/register/driver">
                <Car className="size-4" aria-hidden /> I have a car
              </ButtonLink>
            </div>
            <p className="mt-4 text-white/70">
              Already registered?{' '}
              <Link to="/login" className="font-semibold text-white underline underline-offset-4">
                Log in
              </Link>
            </p>
          </div>
          <ExampleTicket />
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-10 md:grid-cols-[1fr_1.6fr]">
          <div>
            <h2 className="text-3xl font-bold">Built for people who will share a car</h2>
            <p className="text-muted mt-3">
              These are rules the system enforces, not promises on a poster.
            </p>
            <Link
              to="/how-it-works"
              className="text-teal mt-4 inline-flex items-center gap-1 font-semibold"
            >
              See how a ride works <ArrowRight className="size-4" aria-hidden />
            </Link>
          </div>
          <ul className="divide-line border-line divide-y border-y">
            {trust.map((item) => (
              <li key={item.title} className="flex gap-4 py-5">
                <item.icon className="text-teal mt-0.5 size-6 shrink-0" aria-hidden />
                <div>
                  <h3 className="text-lg font-bold">{item.title}</h3>
                  <p className="text-muted">{item.text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </>
  )
}
