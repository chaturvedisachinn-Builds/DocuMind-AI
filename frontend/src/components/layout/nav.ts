import { LayoutDashboard, Library, ScanSearch, BarChart3, Settings, type LucideIcon } from 'lucide-react'
export interface NavItem { to: string; label: string; icon: LucideIcon; stage: number }
export const NAV: NavItem[] = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, stage: 3 },
  { to: '/library', label: 'Library', icon: Library, stage: 3 },
  { to: '/workspace', label: 'Workspace', icon: ScanSearch, stage: 4 },
  { to: '/analytics', label: 'Analytics', icon: BarChart3, stage: 6 },
  { to: '/settings', label: 'Settings', icon: Settings, stage: 6 },
]
