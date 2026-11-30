import { useEffect, useState } from 'react'; import { useReducedMotion } from 'motion/react'
import { useUI } from '../../store/ui'; import { cn } from '../../lib/cn'
// Signature "Illumination": pages light up one by one. Purely illustrative; claims no real parsing.
export function PageIllumination({ pages = 12 }: { pages?: number }) {
  const sys = useReducedMotion(); const manual = useUI((s) => s.reduceMotion); const still = !!sys || manual
  const [lit, setLit] = useState(still ? pages : 0)
  useEffect(() => {
    if (still) { setLit(pages); return }
    const t = setInterval(() => setLit((l) => (l >= pages + 3 ? 0 : l + 1)), 420)
    return () => clearInterval(t)
  }, [still, pages])
  return (<div className="flex flex-wrap gap-2" role="img" aria-label="Illustration of pages being read one by one. Sample animation, not live data.">
    {Array.from({ length: pages }, (_, i) => { const on = i < lit; return (
      <div key={i} className={cn('flex h-12 w-9 flex-col gap-1 rounded-md border p-1.5 transition-colors duration-300', on ? 'border-evidence/70 bg-evidence/10' : 'border-line/60 bg-raised')}>
        {[0, 1, 2].map((n) => <span key={n} className={cn('h-0.5 rounded-full transition-colors duration-300', on ? 'bg-evidence' : 'bg-line', n === 2 && 'w-2/3')} />)}
      </div>) })}
  </div>)
}
