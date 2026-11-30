// Shared motion presets: transform/opacity only. Reduced motion is handled by <MotionConfig> in App.
export const ease = [0.22, 1, 0.36, 1] as const
export const dur = { fast: 0.12, base: 0.22, slow: 0.42 } as const
export const pageTransition = { initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 }, transition: { duration: dur.base, ease } }
export const fadeUp = (i = 0) => ({ initial: { opacity: 0, y: 10 }, animate: { opacity: 1, y: 0 }, transition: { duration: dur.base, ease, delay: Math.min(i, 6) * 0.04 } })
export const hoverLift = { y: -3, transition: { duration: dur.fast, ease } }
export const sidebarSpring = { type: 'spring', stiffness: 380, damping: 36 } as const
