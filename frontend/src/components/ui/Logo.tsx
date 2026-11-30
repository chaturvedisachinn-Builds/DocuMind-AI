export function LogoMark({ size = 28 }: { size?: number }) {
  return (<svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
    <defs><linearGradient id="dm-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="rgb(var(--blue))"/><stop offset="1" stopColor="rgb(var(--cyan))"/></linearGradient></defs>
    <rect x="5" y="3" width="16" height="22" rx="3" fill="none" stroke="url(#dm-g)" strokeWidth="1.8"/>
    <path d="M10 10h6M10 14h4" stroke="rgb(var(--t3))" strokeWidth="1.6" strokeLinecap="round"/>
    <path d="M16 17 Q24 17 27 26" stroke="url(#dm-g)" strokeWidth="1.8" fill="none" strokeLinecap="round"/>
    <circle cx="27" cy="26" r="2" fill="rgb(var(--cyan))"/></svg>)
}
