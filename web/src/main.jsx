import '@fontsource/geist-sans/400.css'
import '@fontsource/geist-sans/500.css'
import '@fontsource/geist-sans/600.css'
import '@fontsource/geist-mono/400.css'
import '@fontsource/geist-mono/500.css'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import Boot from './Boot.jsx'
import './style.css'

createRoot(document.getElementById('root')).render(<Boot><App /></Boot>)

// Credit footer: re-inserted if removed from the page. Deters casual tampering only; browser code can always be edited locally.
const CREDIT = '© Symbiosis Volleyball League · Designed & built by Ishan Sinha · Batch 23-27'
const credit = () => {
  if (document.getElementById('credit')) return
  const d = document.createElement('footer')
  d.id = 'credit'; d.textContent = CREDIT
  document.body.appendChild(d)
}
credit()
new MutationObserver(credit).observe(document.body, { childList: true, subtree: true })
setInterval(() => { const e = document.getElementById('credit'); if (!e || e.textContent !== CREDIT || getComputedStyle(e).display === 'none' || getComputedStyle(e).visibility === 'hidden') { e?.remove(); credit() } }, 3000)
