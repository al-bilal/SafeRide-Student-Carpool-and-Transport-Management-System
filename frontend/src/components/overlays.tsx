import * as Dialog from '@radix-ui/react-dialog'
import { CheckCircle2, X, XCircle } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useCallback, useMemo, useState, type ReactNode } from 'react'

import { ToastContext } from '../hooks/useToast'
import { Button } from './ui'

interface ConfirmProps {
  trigger: ReactNode
  title: string
  children: ReactNode
  confirmLabel: string
  danger?: boolean
  onConfirm: () => Promise<unknown>
}

/** A modal that asks before a consequential action and stays open until it finishes. */
export function ConfirmDialog(props: ConfirmProps) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)

  async function confirm() {
    setBusy(true)
    try {
      await props.onConfirm()
    } catch {
      // The caller reports the failure; the dialog only needs to close.
    } finally {
      setBusy(false)
      setOpen(false)
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger asChild>{props.trigger}</Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay asChild>
          <motion.div
            className="bg-navy/55 fixed inset-0 z-40"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          />
        </Dialog.Overlay>
        <Dialog.Content className="fixed inset-0 z-50 grid place-items-center p-4">
          <motion.div
            className="bg-surface shadow-pop max-h-full w-full max-w-md overflow-y-auto rounded-xl p-6"
            initial={{ opacity: 0, y: 14, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.18 }}
          >
            <Dialog.Title className="font-display text-xl font-bold">{props.title}</Dialog.Title>
            <Dialog.Description asChild>
              <div className="text-muted mt-2">{props.children}</div>
            </Dialog.Description>
            <div className="mt-6 flex flex-wrap justify-end gap-2">
              <Dialog.Close asChild>
                <Button variant="secondary">Keep as it is</Button>
              </Dialog.Close>
              <Button variant={props.danger ? 'danger' : 'primary'} busy={busy} onClick={confirm}>
                {props.confirmLabel}
              </Button>
            </div>
          </motion.div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

interface Toast {
  id: number
  message: string
  failed: boolean
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const remove = useCallback(
    (id: number) => setToasts((list) => list.filter((t) => t.id !== id)),
    [],
  )
  const push = useCallback(
    (message: string, failed: boolean) => {
      const id = Date.now() + Math.random()
      setToasts((list) => [...list.slice(-2), { id, message, failed }])
      window.setTimeout(() => remove(id), failed ? 7000 : 4000)
    },
    [remove],
  )
  const value = useMemo(
    () => ({
      success: (message: string) => push(message, false),
      error: (error: unknown) =>
        push(error instanceof Error ? error.message : 'Something went wrong.', true),
    }),
    [push],
  )

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed inset-x-4 bottom-20 z-[60] flex flex-col items-end gap-2 sm:inset-x-auto sm:right-6 lg:bottom-6"
      >
        <AnimatePresence>
          {toasts.map((toast) => (
            <motion.div
              key={toast.id}
              layout
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, x: 24 }}
              className="bg-navy shadow-pop pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-lg px-4 py-3 text-white"
            >
              {toast.failed ? (
                <XCircle className="mt-0.5 size-5 shrink-0 text-[#ff9c94]" aria-hidden />
              ) : (
                <CheckCircle2 className="text-mint mt-0.5 size-5 shrink-0" aria-hidden />
              )}
              <p className="flex-1">{toast.message}</p>
              <button onClick={() => remove(toast.id)} aria-label="Dismiss" className="opacity-70">
                <X className="size-4" />
              </button>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  )
}
