import { useEffect } from 'react'; import { BrowserRouter, Routes, Route } from 'react-router-dom'; import { MotionConfig } from 'motion/react'
import { Shell } from './Shell'; import { Placeholder } from '../features/Placeholder'; import { useUI } from '../store/ui'
import { Research } from '../features/Research'
import { Dashboard } from '../features/Dashboard'; import { Library } from '../features/Library'; import { Workspace } from '../features/Workspace'; import { Analytics } from '../features/Analytics'; import { Settings } from '../features/Settings'
export default function App() {
  const { theme, reduceMotion } = useUI()
  useEffect(() => { document.documentElement.dataset.theme = theme; document.documentElement.dataset.reduceMotion = String(reduceMotion) }, [theme, reduceMotion])
  return (<MotionConfig reducedMotion={reduceMotion ? 'always' : 'user'}><BrowserRouter>
    <Routes><Route element={<Shell />}>
      <Route path="/" element={<Dashboard />} /><Route path="/library" element={<Library />} />
      <Route path="/workspace" element={<Workspace />} /><Route path="/research" element={<Research />} /><Route path="/analytics" element={<Analytics />} />
      <Route path="/settings" element={<Settings />} />
      <Route path="*" element={<Placeholder />} /></Route></Routes></BrowserRouter></MotionConfig>)
}
