import { ButtonLink } from '../../components/ui'
import { useMeta } from '../../services/queries'

export function About() {
  return (
    <article className="mx-auto max-w-3xl px-4 py-14 sm:px-6">
      <h1 className="text-4xl font-extrabold">About SafeRide</h1>
      <p className="text-muted mt-4 text-xl">
        Many students drive to campus with three empty seats while others on the same road struggle
        to find affordable transport. SafeRide connects the two.
      </p>
      <h2 className="mt-10 text-2xl font-bold">What it aims to do</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5">
        <li>Make the daily university commute cheaper for drivers and passengers alike.</li>
        <li>Replace scattered group-chat arrangements with one clear record of who is riding.</li>
        <li>Keep seat counts and fuel shares correct automatically.</li>
      </ul>
      <h2 className="mt-10 text-2xl font-bold">What it does not do</h2>
      <p className="mt-3">
        SafeRide has no GPS tracking, maps or payments, and it does not verify driving licences or
        vehicle documents. Treat it as a way to arrange a ride with a fellow student, and use your
        own judgement about who you travel with.
      </p>
      <h2 className="mt-10 text-2xl font-bold">The project</h2>
      <p className="mt-3">
        SafeRide is a semester project for Object-Oriented Programming. The business rules live in a
        Python domain model that serves both this website and a command-line application.
      </p>
    </article>
  )
}

export function HowItWorks() {
  const meta = useMeta()
  const cutoff = meta.data?.cancellation_cutoff_minutes ?? 60
  const paths = [
    {
      title: 'If you drive',
      to: '/register/driver',
      action: 'Register as a driver',
      steps: [
        ['Add your car', 'Enter its registration number and how many people it seats.'],
        ['Publish a ride', 'Give the route, date, time, spare seats and a fuel estimate.'],
        ['Review requests', 'Accept or reject each passenger. Accepted seats come off the ride.'],
        ['Complete the trip', 'After departure, mark it completed to move it into history.'],
      ],
    },
    {
      title: 'If you need a lift',
      to: '/register/passenger',
      action: 'Register as a passenger',
      steps: [
        ['Search', 'Filter by where you start, where you are going, the date and seats needed.'],
        ['Request seats', 'You see your estimated share before you send the request.'],
        ['Wait for approval', 'The driver’s number appears once your seat is confirmed.'],
        ['Ride, or cancel early', `Confirmed seats can be cancelled up to ${cutoff} minutes before departure.`],
      ],
    },
  ]
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
      <h1 className="text-4xl font-extrabold">How it works</h1>
      <div className="mt-10 grid gap-12 md:grid-cols-2">
        {paths.map((path) => (
          <section key={path.title}>
            <h2 className="text-2xl font-bold">{path.title}</h2>
            <ol className="mt-5">
              {path.steps.map(([title, text], index) => (
                <li key={title} className="relative flex gap-4 pb-7 last:pb-0">
                  {index < path.steps.length - 1 && (
                    <span aria-hidden className="bg-line-strong absolute top-8 bottom-0 left-4 w-0.5" />
                  )}
                  <span className="bg-navy font-display z-10 grid size-8 shrink-0 place-items-center rounded-full font-bold text-white">
                    {index + 1}
                  </span>
                  <div>
                    <h3 className="text-lg font-bold">{title}</h3>
                    <p className="text-muted">{text}</p>
                  </div>
                </li>
              ))}
            </ol>
            <ButtonLink to={path.to} className="mt-6">
              {path.action}
            </ButtonLink>
          </section>
        ))}
      </div>
    </div>
  )
}
