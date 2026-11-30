import { FlaskConical } from 'lucide-react'
// Persistent honesty marker for any mock-backed surface.
export function SampleBadge({ label = 'Sample data' }: { label?: string }) {
  return (<span className="inline-flex items-center gap-1 rounded-full border border-warn/40 bg-warn/10 px-2 py-0.5 font-mono text-[11px] text-warn">
    <FlaskConical size={12} aria-hidden="true" />{label}</span>)
}
