import { Search } from 'lucide-react'; import { cn } from '../../lib/cn'
export function SearchField({ value, onChange, label, className }: { value: string; onChange(v: string): void; label: string; className?: string }) {
  return (<label className={cn('relative block', className)}><span className="sr-only">{label}</span>
    <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-t3" aria-hidden="true" />
    <input value={value} onChange={(e) => onChange(e.target.value)} placeholder={label} className="field pl-9" /></label>)
}
export function Segmented<T extends string>({ options, value, onChange, label }: { options: readonly (readonly [T, string])[]; value: T; onChange(v: T): void; label: string }) {
  return (<div role="group" aria-label={label} className="inline-flex rounded-ctl border border-line/60 bg-base p-1">
    {options.map(([k, l]) => <button key={k} type="button" onClick={() => onChange(k)} aria-pressed={value === k}
      className={cn('h-8 rounded-md px-3 text-sm transition-colors duration-fast', value === k ? 'bg-brand/15 text-t1 shadow-raise' : 'text-t2 hover:text-t1')}>{l}</button>)}</div>)
}
export function Switch({ checked, onChange, label }: { checked: boolean; onChange(v: boolean): void; label: string }) {
  return (<button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)}
    className={cn('relative h-6 w-11 shrink-0 rounded-full border transition-colors duration-base', checked ? 'border-brand bg-brand' : 'border-line bg-field')}>
    <span className={cn('absolute left-0.5 top-0.5 h-[18px] w-[18px] rounded-full bg-white transition-transform duration-base ease-out', checked && 'translate-x-5')} /></button>)
}
