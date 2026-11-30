import { useEffect, useRef, type ReactNode } from 'react'; import { AnimatePresence, motion } from 'motion/react'; import { X } from 'lucide-react'
import { ease, dur } from '../../lib/motion'; import { cn } from '../../lib/cn'
const FOCUSABLE = 'button:not([disabled]),[href],input,[role="switch"]'
// Shared Modal / Drawer: Esc closes, Tab is trapped, focus returns to the trigger, body scroll locked.
export function Overlay({ open, onClose, title, variant = 'modal', children }: { open: boolean; onClose(): void; title: string; variant?: 'modal' | 'drawer'; children: ReactNode }) {
  const panel = useRef<HTMLDivElement>(null); const close = useRef(onClose); close.current = onClose
  useEffect(() => {
    if (!open) return
    const prev = document.activeElement as HTMLElement | null; panel.current?.focus()
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') return close.current()
      if (e.key !== 'Tab' || !panel.current) return
      const f = Array.from(panel.current.querySelectorAll<HTMLElement>(FOCUSABLE)); if (!f.length) return
      const a = document.activeElement
      if (e.shiftKey && (a === f[0] || a === panel.current)) { e.preventDefault(); f[f.length - 1].focus() }
      else if (!e.shiftKey && a === f[f.length - 1]) { e.preventDefault(); f[0].focus() }
    }
    document.addEventListener('keydown', key); document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', key); document.body.style.overflow = ''; prev?.focus() }
  }, [open])
  const drawer = variant === 'drawer'
  return (<AnimatePresence>{open && (
    <div className={cn('fixed inset-0 z-50 flex', drawer ? 'justify-end' : 'items-center justify-center p-4')}>
      <motion.div className="absolute inset-0 bg-bg/70 backdrop-blur-sm" onClick={onClose} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: dur.base }} />
      <motion.div ref={panel} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}
        initial={drawer ? { x: '100%' } : { opacity: 0, y: 8, scale: 0.97 }} animate={drawer ? { x: 0 } : { opacity: 1, y: 0, scale: 1 }} exit={drawer ? { x: '100%' } : { opacity: 0, scale: 0.97 }} transition={{ duration: dur.base, ease }}
        className={cn('surface-raised relative flex flex-col gap-4 p-6 outline-none shadow-overlay', drawer ? 'h-full w-[min(26rem,100%)] rounded-l-sheet rounded-r-none' : 'w-full max-w-md rounded-sheet')}>
        <div className="flex items-center justify-between"><h2 className="text-xl font-semibold">{title}</h2>
          <button type="button" onClick={onClose} aria-label="Close" className="btn-ghost h-9 w-9 px-0"><X size={18} strokeWidth={1.5} /></button></div>
        {children}</motion.div></div>)}</AnimatePresence>)
}
