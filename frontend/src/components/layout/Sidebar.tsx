import { NavLink } from 'react-router-dom'; import { motion } from 'motion/react'
import { PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { NAV } from './nav'; import { useUI } from '../../store/ui'; import { LogoMark } from '../ui/Logo'
import { sidebarSpring } from '../../lib/motion'; import { cn } from '../../lib/cn'
export function Sidebar() {
  const { sidebarExpanded: open, toggleSidebar } = useUI()
  const fade = { initial: false as const, animate: { opacity: open ? 1 : 0 }, transition: { delay: open ? 0.12 : 0, duration: 0.15 } }
  return (
    <motion.aside initial={false} animate={{ width: open ? 248 : 72 }} transition={sidebarSpring}
      className="sticky top-0 z-20 hidden h-dvh shrink-0 flex-col border-r border-line/60 bg-base md:flex" aria-label="Primary">
      <div className="flex h-16 items-center gap-3 overflow-hidden px-5">
        <LogoMark />
        <motion.span {...fade} className="whitespace-nowrap font-display text-lg font-semibold" aria-hidden={!open}>DocuMind<span className="text-evidence"> AI</span></motion.span>
      </div>
      <nav className="flex flex-1 flex-col gap-1 px-3 py-2">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === '/'} title={label} aria-label={label}
            className={({ isActive }) => cn('relative flex h-11 items-center gap-3 overflow-hidden rounded-ctl px-3.5 text-sm transition-colors',
              isActive ? 'text-t1' : 'text-t2 hover:bg-raised hover:text-t1')}>
            {({ isActive }) => (<>
              {isActive && <motion.span layoutId="nav-active" className="absolute inset-0 rounded-ctl border border-brand/50 bg-brand/10" transition={sidebarSpring} />}
              {isActive && <span className="absolute left-0 top-2.5 h-6 w-0.5 rounded-full bg-thread" />}
              <Icon size={20} strokeWidth={1.5} className={cn('relative shrink-0', isActive && 'text-evidence')} aria-hidden="true" />
              <motion.span {...fade} className="relative whitespace-nowrap" aria-hidden={!open}>{label}</motion.span>
            </>)}
          </NavLink>))}
      </nav>
      <button onClick={toggleSidebar} aria-expanded={open} aria-label={open ? 'Collapse sidebar' : 'Expand sidebar'}
        className="m-3 flex h-10 items-center gap-3 rounded-ctl px-3.5 text-sm text-t3 hover:bg-raised hover:text-t1">
        {open ? <PanelLeftClose size={20} strokeWidth={1.5} /> : <PanelLeftOpen size={20} strokeWidth={1.5} />}
        {open && <span>Collapse</span>}
      </button>
    </motion.aside>)
}
