import { Outlet, useLocation } from 'react-router-dom'; import { motion } from 'motion/react'
import { Sidebar } from '../components/layout/Sidebar'; import { TopBar } from '../components/layout/TopBar'; import { MobileNav } from '../components/layout/MobileNav'
import { pageTransition } from '../lib/motion'
export function Shell() {
  const { pathname } = useLocation()
  return (<div className="flex min-h-dvh">
    <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-ctl focus:bg-brand focus:px-4 focus:py-2 focus:text-white">Skip to content</a>
    <Sidebar />
    <div className="flex min-w-0 flex-1 flex-col"><TopBar />
      <main id="main" tabIndex={-1} className="min-w-0 flex-1 px-4 pb-24 pt-6 md:px-8 md:pb-10">
        <motion.div key={pathname} {...pageTransition}><Outlet /></motion.div></main></div>
    <MobileNav /></div>)
}
