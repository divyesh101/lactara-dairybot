import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import './index.css'
import App from './App.jsx'

// One-time data-theme bootstrap before paint to avoid flash-of-wrong-theme.
const savedTheme = localStorage.getItem('dairybot_theme');
const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches;
const initialTheme = savedTheme || (prefersDark ? 'dark' : 'light');
document.documentElement.setAttribute('data-theme', initialTheme);

// MotionConfig reducedMotion="user" tells framer-motion to honour the OS-level
// `prefers-reduced-motion` setting everywhere — animations downgrade to a fade
// instead of motion. One-line global accessibility win.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <MotionConfig reducedMotion="user">
        <App />
      </MotionConfig>
    </BrowserRouter>
  </StrictMode>,
)
