import { useEffect, useState } from 'react'

export const API = import.meta.env.VITE_API || ''  // empty = same server; set to the Render address when the page is hosted elsewhere (Netlify)

// The bouncing volleyball, used for every loading moment in the app
export function Ball({ size = 96, bounce = true }) {
  return (
    <svg className={bounce ? 'ball' : 'ball spin'} viewBox="0 0 100 100" width={size} height={size} aria-hidden="true">
      <defs><clipPath id="bc"><circle cx="50" cy="50" r="46" /></clipPath></defs>
      <circle cx="50" cy="50" r="46" fill="#f4f1e8" />
      <g clipPath="url(#bc)" fill="none" strokeWidth="9" strokeLinecap="round">
        <path d="M-5 38 C 25 20, 55 22, 105 48" stroke="#ffb703" />
        <path d="M-5 66 C 30 50, 62 54, 105 76" stroke="#1d7ee0" />
        <path d="M30 -5 C 22 30, 40 62, 72 105" stroke="#ffb703" />
      </g>
      <circle cx="50" cy="50" r="46" fill="none" stroke="#0b1220" strokeWidth="3" />
    </svg>
  )
}

// Full-screen loader with the league name
export function Loader({ text = 'Warming up the court…', sub, children }) {
  return (
    <div className="boot" role="status" aria-live="polite">
      <div className="ballwrap"><Ball /><div className="ballshadow" /></div>
      <h2>Symbiosis Volleyball League</h2>
      <p className="mut">{text}{sub ? ' ' + sub : ''}</p>
      {children}
    </div>
  )
}

// Waits for the server to answer, so a sleeping free server shows a volleyball instead of a blank page or the host's loading screen
export default function Boot({ children }) {
  const [up, setUp] = useState(false), [slow, setSlow] = useState(false), [secs, setSecs] = useState(0)

  useEffect(() => {
    let dead = false
    const slowTimer = setTimeout(() => !dead && setSlow(true), 700)  // a quick answer never flashes the loader
    const clock = setInterval(() => !dead && setSecs(s => s + 1), 1000)
    ;(async () => {
      while (!dead) {
        try {
          const r = await fetch(API + '/api/health', { cache: 'no-store' })
          const j = r.ok ? await r.json() : null
          if (j && 'storage' in j) { setUp(true); return }  // only our server answers with "storage"; a host's wake-up page does not
        } catch { /* still asleep or starting */ }
        await new Promise(r => setTimeout(r, 2000))
      }
    })()
    return () => { dead = true; clearTimeout(slowTimer); clearInterval(clock) }
  }, [])

  if (up) return children
  if (!slow) return null
  return (
    <Loader sub={secs > 8 ? 'The first visit can take up to a minute.' : ''}>
      {secs > 90 && <p className="mut">Still waiting. <button onClick={() => location.reload()}>Try again</button></p>}
    </Loader>
  )
}
