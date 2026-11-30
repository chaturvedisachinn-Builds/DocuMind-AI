import { NAV } from '../components/layout/nav'; import { useLocation } from 'react-router-dom'
export function Placeholder() {
  const { pathname } = useLocation(); const item = NAV.find((n) => (n.to === '/' ? pathname === '/' : pathname.startsWith(n.to)))
  return (<section className="surface mx-auto max-w-2xl p-8 text-center">
    {item && <item.icon size={28} strokeWidth={1.5} className="mx-auto mb-4 text-evidence" aria-hidden="true" />}
    <h2 className="text-2xl font-semibold">{item?.label ?? 'Not found'}</h2>
    <p className="mt-2 text-sm text-t2">{item ? `This screen is built in Stage ${item.stage}. Stage 2 delivers the shell, routing and design tokens only.` : 'No such page.'}</p></section>)
}
