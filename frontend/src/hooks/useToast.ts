import { createContext, useContext } from 'react'

export interface Toasts {
  success: (message: string) => void
  error: (error: unknown) => void
}

export const ToastContext = createContext<Toasts>({ success: () => {}, error: () => {} })
export const useToast = () => useContext(ToastContext)
