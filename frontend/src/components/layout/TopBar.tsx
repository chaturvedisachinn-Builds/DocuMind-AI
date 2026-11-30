import { useLocation } from 'react-router-dom'; import { Sun, Moon } from 'lucide-react'
import { NAV } from './nav'; import { useUI } from '../../store/ui'; import { LogoMark } from '../ui/Logo'; import { USE_MOCK } from '../../services/api/config'
export function TopBar() {
  const { pathname } = useLocation(); const { theme, toggleTheme } = useUI()
  const current = NAV.find((n) => (n.to === '/' ? pathname === '/' : pathname.startsWith(n.to)))?.label ?? 'DocuMind'
  return (<header className="sticky top-0 z-10 flex h-16 items-center justify-between gap-3 border-b border-line/60 bg-bg/80 px-4 backdrop-blur md:px-8">
    <div className="flex items-center gap-3"><span className="md:hidden"><LogoMark /></span>
      <h1 className="font-display text-lg font-semibold">{current}</h1></div>
    <div className="flex items-center gap-3">
      <span className="rounded-full border border-line/60 px-2.5 py-1 font-mono text-[11px] text-t2" title="Set via VITE_USE_MOCK">
        data: {USE_MOCK ? 'mock adapter' : 'http adapter'}</span>
      <button onClick={toggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
        className="grid h-10 w-10 place-items-center rounded-ctl text-t2 hover:bg-raised hover:text-t1">
        {theme === 'dark' ? <Sun size={20} strokeWidth={1.5} /> : <Moon size={20} strokeWidth={1.5} />}</button>
    </div></header>)
}
