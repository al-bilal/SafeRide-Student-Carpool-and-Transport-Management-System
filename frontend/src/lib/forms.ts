import type { FieldValues, Path, UseFormReturn } from 'react-hook-form'

import { ApiError } from '../services/api'

/** Show a server rule violation beside its field, or above the form if it has none. */
export function applyServerError<T extends FieldValues>(form: UseFormReturn<T>, error: unknown) {
  const message = error instanceof Error ? error.message : 'Something went wrong.'
  const field = error instanceof ApiError ? error.field : null
  if (field && field in form.getValues()) {
    form.setError(field as Path<T>, { message }, { shouldFocus: true })
  } else {
    form.setError('root', { message })
  }
}
