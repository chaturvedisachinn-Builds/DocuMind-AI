import { create } from 'zustand'; import { persist } from 'zustand/middleware'
export type Theme = 'dark' | 'light'
interface UI { theme: Theme; sidebarExpanded: boolean; reduceMotion: boolean
  toggleTheme(): void; toggleSidebar(): void; setReduceMotion(v: boolean): void }
export const useUI = create<UI>()(persist((set) => ({
  theme: 'dark', sidebarExpanded: true, reduceMotion: false,
  toggleTheme: () => set((s) => ({ theme: s.theme === 'dark' ? 'light' : 'dark' })),
  toggleSidebar: () => set((s) => ({ sidebarExpanded: !s.sidebarExpanded })),
  setReduceMotion: (reduceMotion) => set({ reduceMotion }),
}), { name: 'documind-ui' }))
