import { ChevronDown, ReceiptText } from 'lucide-react'

import { ExpenseBreakdown } from '../../components/rides'
import { Badge, EmptyState, Figures, Loaded, PageHeader } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { dayLabel, money, timeLabel } from '../../lib/format'
import { useExpenses } from '../../services/queries'

export function Expenses() {
  const { user } = useAuth()
  const driver = user?.role === 'driver'
  const report = useExpenses()
  return (
    <>
      <PageHeader
        title={driver ? 'Expense management' : 'Expense history'}
        description="Fuel estimates split equally between the driver and each confirmed passenger seat."
      />
      <Loaded query={report}>
        {(data) => (
          <div className="space-y-6">
            <Figures
              items={[
                { label: 'Your share, upcoming', value: money(data.upcoming_total) },
                { label: 'Your share, completed', value: money(data.completed_total) },
                ...(driver
                  ? [{ label: 'Covered by passengers', value: money(data.recovered_total) }]
                  : []),
              ]}
            />
            {data.lines.length === 0 ? (
              <EmptyState icon={ReceiptText} title="No expenses yet">
                {driver ? 'Publish a ride to see its split.' : 'Request a seat to see its estimate.'}
              </EmptyState>
            ) : (
              <ul className="panel divide-line divide-y">
                {data.lines.map((line) => (
                  <li key={line.ride.id}>
                    <details className="group">
                      <summary className="hover:bg-paper flex list-none items-center gap-4 p-4">
                        <span className="min-w-0 flex-1">
                          <span className="block font-semibold">
                            {line.ride.departure} to {line.ride.destination}
                          </span>
                          <span className="text-muted text-sm">
                            {dayLabel(line.ride.travel_date)} at {timeLabel(line.ride.departure_time)}
                          </span>
                        </span>
                        <span className="max-sm:hidden">
                          <Badge status={line.confirmed ? line.ride.status : 'pending'} />
                        </span>
                        <span className="tnum text-right font-bold">{money(line.my_share)}</span>
                        <ChevronDown className="text-muted size-5 shrink-0 transition-transform group-open:rotate-180" aria-hidden />
                      </summary>
                      <div className="bg-paper px-4 py-2">
                        {!line.confirmed && (
                          <p className="text-amber py-1 font-semibold">
                            Your request is pending; the amount shown applies if it is accepted.
                          </p>
                        )}
                        <ExpenseBreakdown expense={line.expense} />
                      </div>
                    </details>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Loaded>
    </>
  )
}
