import { NavLink } from 'react-router-dom'; import { NAV } from './nav'; import { cn } from '../../lib/cn'
export function MobileNav() {
  return (<nav aria-label="Primary" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line/60 bg-base/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden">
    {NAV.map(({ to, label, icon: Icon }) => (
      <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => cn('flex min-h-14 flex-col items-center justify-center gap-1 text-[11px]', isActive ? 'text-evidence' : 'text-t2')}>
        <Icon size={20} strokeWidth={1.5} aria-hidden="true" />{label}</NavLink>))}
  </nav>)
}
