import { useMeta } from '../services/queries'

/** Suggestions for location inputs; any other place can still be typed. */
export function LocationList() {
  const meta = useMeta()
  return (
    <datalist id="locations">
      {meta.data?.locations.map((place) => <option key={place} value={place} />)}
    </datalist>
  )
}
