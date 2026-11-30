import type { Config } from 'tailwindcss'
const c = (n: string) => `rgb(var(--${n}) / <alpha-value>)`
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: { extend: {
    colors: { bg: c('bg'), base: c('base'), panel: c('panel'), raised: c('raised'), field: c('field'), line: c('line'),
      brand: c('blue'), evidence: c('cyan'), synth: c('violet'), ok: c('emerald'), warn: c('amber'), danger: c('rose'),
      t1: c('t1'), t2: c('t2'), t3: c('t3') },
    fontFamily: { display: ['"Bricolage Grotesque Variable"', 'sans-serif'], sans: ['"Geist Variable"', 'system-ui', 'sans-serif'],
      serif: ['"Newsreader Variable"', 'Georgia', 'serif'], mono: ['"JetBrains Mono Variable"', 'ui-monospace', 'monospace'] },
    borderRadius: { ctl: '8px', card: '14px', sheet: '20px' },
    backgroundImage: { thread: 'linear-gradient(135deg, rgb(var(--blue)), rgb(var(--cyan)))' },
    boxShadow: { raise: 'var(--shadow-2)' },
  } },
} satisfies Config
