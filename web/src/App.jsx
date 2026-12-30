import { useEffect, useRef, useState } from 'react'
import { ArrowLeftRight, CalendarDays, Megaphone, Flag, LockOpen, Check, Crown, Gavel, Lock, Menu, Pause, Pencil, Play, Redo2, Search, Shuffle, Star, Trash2, TriangleAlert, Undo2, X } from 'lucide-react'
import { API, Ball, Loader } from './Boot.jsx'

// one line-icon set, one size and stroke; icons take the colour of the text around them
const I = ({ c: C, s = 16 }) => <C className="ico" size={s} strokeWidth={1.5} aria-hidden="true" />

// 135000 -> "1 Lakh 35 Thousand" (amounts are shown in words, not digits)
const inr = n => {
  n = Math.round(Number(n)); if (!n) return '₹ 0'
  const lk = Math.floor(n / 100000), th = Math.floor((n % 100000) / 1000), h = n % 1000
  return '₹ ' + [lk && `${lk} Lakh`, th && `${th} Thousand`, h && `${h} Hundred`.replace(/^(\d+) Hundred$/, (_, x) => x >= 100 && x % 100 === 0 ? `${x / 100} Hundred` : x)].filter(Boolean).join(' ')
}
const fmtLog = m => m.replace(/Rs ([\d,]+)/g, (_, x) => inr(+x.replace(/,/g, '')))
const load = () => { try { return JSON.parse(localStorage.svl) } catch { return null } }
const OK = { setPotm: 'Player of the match saved', clearLog: 'Live log cleared', undoLast: 'Undone', redoLast: 'Redone', pullForward: 'Matches pulled forward', shiftSchedule: 'Match moved', swapSchedule: 'Matches swapped', setSchedule: 'Schedule saved', autoSchedule: 'League schedule created', genFixtures: 'Fixtures created', setResult: 'Result saved', clearResult: 'Result cleared', tournamentSettings: 'Tournament settings saved', resetTournament: 'Tournament reset', bid: 'Bid placed', start: 'Player is on the block', undo: 'Last bid undone', sold: 'Player sold', unsold: 'Marked unsold', withdraw: 'Player returned to pool',
  assign: 'Player added to team', release: 'Player released and refunded', import: 'Players imported', addPlayer: 'Player added',
  delPlayer: 'Player deleted', clearPlayers: 'All players removed', team: 'Team updated', settings: 'Settings saved', resetAll: 'Auction reset' }
let openDialog = () => {}
const ask = (msg, input, type) => new Promise(res => openDialog({ msg, input, type, res }))   // ask('Sure?') -> true/false ; ask('Name', 'x') -> string | null ; ask('Password', '', 'password') hides what is typed
const COLORS = ['#e63946', '#f77f00', '#2a9d8f', '#8e44ad', '#1d7ee0', '#e84393', '#6ab04c', '#c9a227']
const initials = n => n.split(/\s+/).slice(0, 2).map(w => w[0]).join('').toUpperCase()
const hue = n => `hsl(${[...n].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 360} 55% 42%)`

async function post(url, body) {
  const r = await fetch(API + url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(d.detail || 'Error')
  return d
}

const Logo = ({ size = 40 }) => <img className="logo" src="/logo.webp" alt="Symbiosis Volleyball League" width={size} height={size} style={{ width: size, height: size }} />
const TeamMark = ({ t, size = 40 }) => t.logo
  ? <img className="logo" src={t.logo.startsWith('/api/') ? API + t.logo : t.logo} alt="" width={size} height={size} style={{ width: size, height: size }} />
  : <Avatar name={t.name} cls="sm" size={size} />
// shrink an uploaded image to <=220px and return a webp data URL
const shrink = file => new Promise((ok, no) => {
  const img = new Image(), url = URL.createObjectURL(file)
  img.onload = () => { const k = Math.min(1, 220 / Math.max(img.width, img.height)), c = document.createElement('canvas')
    c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height)
    URL.revokeObjectURL(url); ok(c.toDataURL('image/webp', 0.85)) }
  img.onerror = () => no(new Error('Could not read that image')); img.src = url
})
const Avatar = ({ name, cls = '', size }) => <div className={'avatar ' + cls} style={{ '--c': hue(name), ...(size && { width: size, height: size, fontSize: size * 0.4, display: 'inline-grid', verticalAlign: 'middle' }) }}>{initials(name)}</div>

// Player photo from the Drive link in the sheet (works once the Drive folder is shared "anyone with the link"); falls back to initials
function PlayerMark({ p, cls }) {
  const [bad, setBad] = useState(false)
  if (!p.photo || bad) return <Avatar name={p.name} cls={cls} />
  return <img className={'avatar ' + cls} style={{ objectFit: 'cover' }} alt="" loading="lazy" referrerPolicy="no-referrer"
    src={`https://drive.google.com/thumbnail?id=${p.photo}&sz=w400`} onError={() => setBad(true)} />
}

function Dialog() {
  const [d, setD] = useState(null), [v, setV] = useState('')
  useEffect(() => { openDialog = x => { setV(x.input ?? ''); setD(x) }; return () => { openDialog = () => {} } }, [])
  if (!d) return null
  const done = r => { d.res(r); setD(null) }
  return (
    <div className="overlay" style={{ background: 'rgba(4,7,15,.7)', cursor: 'default' }} onClick={() => done(d.input === undefined ? false : null)}>
      <form className="card" style={{ maxWidth: 420, width: '90%', display: 'grid', gap: 12 }} onClick={e => e.stopPropagation()} onSubmit={e => { e.preventDefault(); done(d.input === undefined ? true : v) }}>
        <b>{d.msg}</b>
        {d.input !== undefined && <input type={d.type || 'text'} aria-label={d.type === 'datetime-local' ? 'Date and time' : d.type === 'password' ? 'Password' : 'Value'} value={v} onChange={e => setV(e.target.value)} autoFocus />}
        <div className="row" style={{ justifyContent: 'flex-end' }}>
          <button type="button" onClick={() => done(d.input === undefined ? false : null)}>Cancel</button>
          <button className="pri" autoFocus={d.input === undefined}>OK</button>
        </div>
      </form>
    </div>
  )
}

const Icon = ({ d, size = 28 }) => <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d}</svg>
const ICONS = {
  lock: <><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></>,
  eye: <><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
}

// rows of at most 4 teams that taper down like a triangle, for any number of teams (8 -> 4,3,1)
function loginRows(teams) {
  const n = teams.length, sizes = []
  if (n === 8) sizes.push(4, 3, 1)
  else { const r = Math.ceil(n / 4); for (let i = 0; i < r; i++) sizes.push(Math.floor(n / r) + (i < n % r ? 1 : 0)) }
  let at = 0
  return sizes.map(k => teams.slice(at, at += k))
}

// first screen: pick the event (SVL 26, SVL 27 ...); the admin can start a new, empty one
function Login({ onLogin }) {
  const [events, setEvents] = useState(null), [ev, setEv] = useState(null), [err, setErr] = useState(''), [mk, setMk] = useState(false), [f, setF] = useState({ name: '', user: '', pass: '', same: true }), [making, setMaking] = useState(false)
  const refresh = () => fetch(API + '/api/event-list').then(r => r.json()).then(setEvents).catch(() => setErr('Could not load the events'))
  useEffect(() => { refresh() }, [])
  if (ev) return <EventLogin ev={ev} back={() => { setEv(null); refresh() }} onLogin={onLogin} />
  const create = async e => {
    e.preventDefault(); setMaking(true); setErr('')
    try { const n = await post('/api/event/new', { name: f.name, user: f.user, pass: f.pass, sameTeams: f.same }); setMk(false); setF({ name: '', user: '', pass: '', same: true }); setEv(n) }
    catch (x) { setErr(x.message) } finally { setMaking(false) }
  }
  return (
    <div className="card login" style={{ maxWidth: 560 }}>
      <Logo size={120} />
      <h2 style={{ margin: 0 }}>Symbiosis Volleyball League</h2>
      <span className="mut">Choose the event</span>
      {!events && !err && <div className="inlineload"><Ball size={36} /> Loading events…</div>}
      <div className="evlist">
        {(list => { const live = list.find(e => !e.ended)   // the newest event whose tournament has not ended is the ongoing one; there may be none
          return list.map(e => <button key={e.id} className={e === live ? 'ongoing' : ''} onClick={() => setEv(e)}>
            {e === live ? <span className="ongoingtag"><i className="dot" />Ongoing</span> : e.ended ? <span className="endedtag">Ended {new Date(e.ended * 1000).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</span> : null}
            <b>{e.name}</b><small className="mut">{e.teams} teams · {e.players} players</small></button>) })([...(events || [])].reverse())}
      </div>
      <button className="choice admin" onClick={() => setMk(o => !o)} style={{ width: '100%' }}>
        <Icon d={ICONS.lock} /><h3>New event</h3><p>Admin only. Starts a fresh event with no players, bids, results or schedule.</p><span className="cta">{mk ? 'Cancel ‹' : 'Create ›'}</span>
      </button>
      {mk && (
        <form onSubmit={create} style={{ display: 'grid', gap: 12, width: '100%', maxWidth: 340, margin: '0 auto' }}>
          <input placeholder="Event name, e.g. SVL 27" aria-label="Event name" value={f.name} maxLength={40} onChange={e => setF({ ...f, name: e.target.value })} autoFocus />
          <input placeholder="User ID" aria-label="Admin user ID" autoComplete="username" value={f.user} onChange={e => setF({ ...f, user: e.target.value })} />
          <input placeholder="Password" aria-label="Admin password" type="password" autoComplete="current-password" value={f.pass} onChange={e => setF({ ...f, pass: e.target.value })} />
          <label className="check"><input type="checkbox" checked={f.same} onChange={e => setF({ ...f, same: e.target.checked })} />Start with the same teams and captains (purses reset)</label>
          <button className="pri" disabled={making || !f.name || !f.user || !f.pass} style={{ padding: '8px 16px', fontSize: 14 }}>{making ? 'Creating…' : 'Create event'}</button>
        </form>
      )}
      <span className="err">{err}</span>
    </div>
  )
}

function EventLogin({ ev, back, onLogin }) {
  const [user, setUser] = useState(''), [pass, setPass] = useState(''), [err, setErr] = useState(''), [teams, setTeams] = useState(null), [adminOpen, setAdminOpen] = useState(false), [signing, setSigning] = useState(false)
  useEffect(() => { fetch(API + '/api/teams?event=' + ev.id).then(r => r.json()).then(setTeams).catch(() => setErr('Could not load teams')) }, [])
  const go = async (url, body) => {
    setSigning(true); setErr('')
    try { const a = await post(url, { ...body, event: ev.id }); const full = { ...a, event: ev.id }; localStorage.svl = JSON.stringify(full); onLogin(full) }
    catch (x) { setErr(x.message); setSigning(false) }
  }
  return (
    <div className="card login" style={{ maxWidth: 720 }}>
      <Logo size={120} />
      <h2 style={{ margin: 0 }}>Symbiosis Volleyball League</h2>
      <span className="mut"><b>{ev.name}</b> · tap your team to enter</span>
      <button className="linkbtn" onClick={back}>‹ All events</button>
      {!teams && !err && <div className="inlineload"><Ball size={36} /> Loading teams…</div>}
      {teams && !teams.length && <span className="mut">No teams in this event yet. The admin adds them after logging in.</span>}
      {signing && <div className="inlineload"><Ball size={28} /> Signing in…</div>}
      <div className="tri">
        {loginRows(teams || []).map((row, i) => (
          <div className="trow" key={i}>
            {row.map(t => <button key={t.id} onClick={() => go('/api/enter', { team: t.id })}><TeamMark t={t} size={64} /><b>{t.name}</b><small className="mut">{t.captain}</small></button>)}
          </div>
        ))}
      </div>
      <hr style={{ width: '100%', borderColor: 'var(--line)', borderStyle: 'solid none none' }} />
      <div className="choices two">
        <button className="choice watch" onClick={() => go('/api/enter', { viewer: true })}>
          <Icon d={ICONS.eye} /><h3>Spectator</h3><p>Auction, standings, schedule and the qualifier graph. View only.</p><span className="cta">Watch ›</span>
        </button>
        <button className={'choice admin' + (adminOpen ? ' open' : '')} onClick={() => setAdminOpen(o => !o)}>
          <Icon d={ICONS.lock} /><h3>Admin</h3><p>Run the auction, enter results and manage the schedule.</p><span className="cta">{adminOpen ? 'Hide login ‹' : 'Admin login ›'}</span>
        </button>
      </div>
      {adminOpen && (
        <form onSubmit={e => { e.preventDefault(); go('/api/login', { user, pass }) }} style={{ display: 'grid', gap: 12, width: '100%', maxWidth: 340, margin: '0 auto' }}>
          <input placeholder="Username" value={user} onChange={e => setUser(e.target.value)} autoFocus />
          <input placeholder="Password" type="password" value={pass} onChange={e => setPass(e.target.value)} />
          <button className="pri" style={{ padding: '8px 16px', fontSize: 14 }}>Enter the auction</button>
        </form>
      )}
      <span className="err">{err}</span>
    </div>
  )
}

function Confetti({ color }) {
  const bits = useRef([...Array(70)].map(() => ({ l: Math.random() * 100, d: 2 + Math.random() * 2.5, w: Math.random() * 0.8, c: Math.random() < 0.5 ? color : COLORS[Math.floor(Math.random() * 8)] }))).current
  return <div className="confetti">{bits.map((b, i) => <i key={i} style={{ left: b.l + '%', animationDuration: b.d + 's', animationDelay: b.w + 's', '--c': b.c }} />)}</div>
}

export default function App() {
  const [auth, setAuth] = useState(() => load() || (location.hash.startsWith('#watch') ? (id => ({ token: id ? id + ':viewer' : 'viewer', role: 'viewer', event: id }))(location.hash.split('/')[1]) : null)), [s, setS] = useState(null), [tab, setTab] = useState('auction'), [flash, setFlash] = useState(null), [toast, setToast] = useState(null), [menu, setMenu] = useState(false), [busy, setBusy] = useState(0), [offline, setOffline] = useState(false)
  const lastLog = useRef(null)
  const logout = () => { delete localStorage.svl; setAuth(null); setS(null); setTab('auction'); setMenu(false) }

  useEffect(() => {
    if (!auth) return
    const es = new EventSource(API + '/api/events?token=' + auth.token)
    es.onmessage = e => {
      const d = JSON.parse(e.data)
      if (d.deleted) { es.close(); logout(); return }  // the admin deleted this event
      const l = d.log[d.log.length - 1]
      if (l && lastLog.current !== null && d.logCount > lastLog.current && /^(SOLD|UNSOLD)/.test(l.m)) setFlash(l.m)  // only a NEW entry, never an old one brought back by undo
      lastLog.current = d.logCount
      setS(d)
    }
    es.onopen = () => setOffline(false)
    let leaving = false; const bye = () => { leaving = true }; window.addEventListener('pagehide', bye); window.addEventListener('beforeunload', bye)  // a reload closes the feed too: that is not a logout
    es.onerror = () => { if (leaving) return; if (es.readyState === 2) logout(); else setOffline(true) }  // the browser retries by itself; show "reconnecting" meanwhile
    return () => { es.close(); window.removeEventListener('pagehide', bye); window.removeEventListener('beforeunload', bye) }
  }, [auth])

  useEffect(() => { document.title = (auth ? tab[0].toUpperCase() + tab.slice(1) + ' · ' : 'Events · ') + (s?.event ? s.event.name + ' · ' : '') + 'Symbiosis Volleyball League' }, [tab, auth, s?.event?.name])
  useEffect(() => { if (toast) { const t = setTimeout(() => setToast(null), 3500); return () => clearTimeout(t) } }, [toast])
  useEffect(() => { if (flash) { const t = setTimeout(() => setFlash(null), 6000); return () => clearTimeout(t) } }, [flash])

  if (!auth) return <Login onLogin={setAuth} />
  if (!s) return <Loader text="Connecting to the court…" />

  const admin = auth.role === 'admin'
  const act = async b => { let shown = false; const t = setTimeout(() => { shown = true; setBusy(n => n + 1) }, 400); try { const d = await post('/api/act', { token: auth.token, ...b }); if (d.msg || OK[b.type]) setToast({ ok: true, m: d.msg || OK[b.type] }); return true } catch (x) { setToast({ ok: false, m: x.message }); return false } finally { clearTimeout(t); if (shown) setBusy(n => n - 1) } }
  const me = s.teams.find(t => t.id === auth.id)
  const col = id => COLORS[Math.max(0, s.teams.findIndex(t => t.id === id)) % COLORS.length]
  const P = { s, act, admin, me, col, token: auth.token, toast: setToast, logout, goTournament: () => { setTab('tournament'); window.scrollTo(0, 0) } }
  const goAuction = () => { setTab('auction'); window.scrollTo(0, 0) }
  const tabs = ['auction', 'players', 'teams', 'tournament', ...(admin ? ['admin'] : [])]
  const sold = flash && /^SOLD/.test(flash) && flash.match(/^SOLD: (.+) to (.+) for (.+)$/)

  return (
    <>
      <header>
        <Logo size={40} /><h1>Symbiosis Volleyball League</h1><span className="chip evchip">{s.event.name}</span>
        {admin && s.undo && (
          <>
            <button className="undo" aria-label="Undo" disabled={!s.undo.label} title={s.undo.label ? 'Undo: ' + s.undo.label : 'Nothing to undo'} onClick={() => act({ type: 'undoLast' })}><I c={Undo2} /> <span className="btxt">Undo</span><span className="ulabel">{s.undo.label || ''}</span></button>
            <button className="undo" aria-label="Redo" disabled={!s.undo.redo} title={s.undo.redo ? 'Redo: ' + s.undo.redo : 'Nothing to redo'} onClick={() => act({ type: 'redoLast' })}><I c={Redo2} /> <span className="btxt">Redo</span></button>
          </>
        )}
        <span className="chip">{admin ? 'Admin' : !me ? 'Spectator' : <><TeamMark t={me} size={22} /> {me.name} · Purse {inr(me.purse)}</>}</span>
        <button onClick={logout}>Logout</button>
      </header>
      <button className="menu" aria-label="Menu" aria-expanded={menu} onClick={() => setMenu(m => !m)}><I c={Menu} /> {tab[0].toUpperCase() + tab.slice(1)}</button>
      <nav className={menu ? 'open' : ''}>{tabs.map(t => <button key={t} className={tab === t ? 'on' : ''} onClick={() => { setTab(t); setMenu(false) }}>{t[0].toUpperCase() + t.slice(1)}</button>)}</nav>
      <main>
        {tab === 'auction' && <Auction {...P} />}
        {tab === 'players' && <Players {...P} goAuction={goAuction} />}
        {tab === 'teams' && <Teams {...P} />}
        {tab === 'tournament' && <Tournament {...P} />}
        {tab === 'admin' && admin && <Admin {...P} />}
      </main>
      <Dialog />
      {(busy > 0 || offline) && <div className="loadpill" role="status"><Ball size={26} />{offline ? 'Reconnecting…' : 'Working…'}</div>}
      {admin && s.storage && (s.storage.error || (s.storage.kind === 'file' && !/^(localhost|127\.)/.test(location.hostname))) && (
        <div className="storebar"><I c={TriangleAlert} /> {s.storage.error ? `Data is not being saved: ${s.storage.error}` : 'Data is saved only on this server\'s own disk and will be lost when it restarts. Connect a database (see the README)'}</div>
      )}
      {toast && <div className={'toast ' + (toast.ok ? 'good' : 'badt')} role="status" onClick={() => setToast(null)}><I c={toast.ok ? Check : TriangleAlert} /> {toast.m}</div>}
      {flash && (
        <div className={'overlay' + (sold ? '' : ' un')} onClick={() => setFlash(null)}>
          {sold && <Confetti color={col(s.teams.find(t => t.name === sold[2])?.id)} />}
          <div className="box">
            {sold ? <><h1>Sold</h1><p><b>{sold[1]}</b></p><p>to {s.teams.find(t => t.name === sold[2]) && <TeamMark t={s.teams.find(t => t.name === sold[2])} size={64} />}</p><p><b>{sold[2]}</b></p><p className="flashprice">{fmtLog(sold[3])}</p></>
              : <><h1>Unsold</h1><p>{flash.replace('UNSOLD: ', '')}</p></>}
          </div>
        </div>
      )}
    </>
  )
}

const isOut = p => (p.unsold || 0) >= 2   // went unsold twice: stays unsold, never returns to the block
const genderOf = p => { const g = String(p?.info?.Gender || '').trim().toLowerCase(); return g.startsWith('f') ? 'Female' : g.startsWith('m') ? 'Male' : null }

// Highest price so far for a gender: the best sale, or the live bid on the block if that is already higher
function topBid(s, g) {
  const sold = s.players.filter(x => x.status === 'sold' && genderOf(x) === g).sort((a, b) => b.price - a.price)[0]
  const cur = s.current, onBlock = cur && cur.team ? s.players.find(x => x.id === cur.player) : null
  const live = onBlock && genderOf(onBlock) === g && (!sold || cur.bid > sold.price) ? { name: onBlock.name, price: cur.bid, team: s.teams.find(t => t.id === cur.team)?.name, live: true } : null
  return live || (sold && { name: sold.name, price: sold.price, team: s.teams.find(t => t.id === sold.team)?.name })
}

function HighestBids({ s, col }) {
  return (
    <>
      <h3>Highest bid so far</h3>
      <div className="grid hb">
        {['Male', 'Female'].map(g => {
          const t = topBid(s, g)
          return (
            <div key={g} className={'card hbcard' + (t?.live ? ' livebid' : '')}>
              <div className="label">{g} players {t?.live && <span className="livetag"><i className="dot" />Live</span>}</div>
              {t ? (
                <>
                  <div className="hbprice" key={t.price}>{inr(t.price)}</div>
                  <div><b>{t.name}</b>{t.team && <span className="mut"> · {t.team}</span>}</div>
                </>
              ) : <div className="mut" style={{ margin: '16px 0' }}>No {g.toLowerCase()} player sold yet</div>}
            </div>
          )
        })}
      </div>
    </>
  )
}

// who bid how much, newest first
function BidList({ bids, s, col, max = 999, winner }) {
  const tm = id => s.teams.find(t => t.id === id)
  return (
    <ul className="bidlist">
      {bids.slice(0, max).map((b, i) => (
        <li key={i} className={winner && i === 0 ? 'top' : ''} style={{ '--c': col(b.team) }}>
          <span>{tm(b.team) ? <TeamMark t={tm(b.team)} size={20} /> : null} {tm(b.team)?.name || b.team}</span>
          <b>{inr(b.amount)}</b>
          {b.t ? <span className="mut">{new Date(b.t * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</span> : <span />}
        </li>
      ))}
      {bids.length > max && <li className="mut more">+ {bids.length - max} earlier bids</li>}
    </ul>
  )
}

function BidHistory({ id, token, s, col, onClose }) {
  const [d, setD] = useState(null), [err, setErr] = useState('')
  useEffect(() => { fetch(API + '/api/bids/' + id + '?token=' + token).then(r => r.ok ? r.json() : Promise.reject()).then(setD).catch(() => setErr('Could not load the bid history')) }, [id])
  const tm = tid => s.teams.find(t => t.id === tid)
  return (
    <div className="overlay" style={{ background: 'rgba(4,7,15,.75)', cursor: 'default' }} onClick={onClose}>
      <div className="card" style={{ maxWidth: 460, width: '92%', maxHeight: '80vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
        <div className="row" style={{ justifyContent: 'space-between' }}><b>Bid history{d ? ': ' + d.player : ''}</b><button onClick={onClose}>Close</button></div>
        {!d && !err && <div className="inlineload"><Ball size={30} /> Loading…</div>}
        {err && <p className="err">{err}</p>}
        {d && (
          <>
            <p className="mut" style={{ margin: '8px 0' }}>{d.status === 'sold' ? `Sold to ${tm(d.winner)?.name} for ${inr(d.price)}` : d.status === 'unsold' ? 'Unsold' : 'Not sold yet'} · {d.bids.length} bid{d.bids.length === 1 ? '' : 's'}</p>
            {d.bids.length ? <BidList bids={[...d.bids].reverse()} s={s} col={col} winner={d.status === 'sold'} /> : <p className="mut">No bids were recorded for this player.</p>}
          </>
        )}
      </div>
    </div>
  )
}

function Auction({ s, act, admin, me, col, goTournament }) {
  const closedAt = s.settings.closedAt, closed = !!closedAt
  const cur = s.current, p = cur && s.players.find(x => x.id === cur.player)
  const lead = cur && s.teams.find(t => t.id === cur.team)
  const n = st => s.players.filter(x => x.status === st).length
  const maxP = Math.max(...s.teams.map(t => t.purse), 1)
  return (
    <>
      <div className="stats">
        <div className="stat"><b>{s.players.length}</b><span>Players</span></div>
        <div className="stat"><b>{n('pool')}</b><span>In pool</span></div>
        <div className="stat"><b>{n('sold')}</b><span>Sold</span></div>
        <div className="stat"><b>{n('unsold')}</b><span>Unsold</span></div>
      </div>
      <div className={'stage' + (closed || !cur ? ' idle' : '')}>
        {closed ? (
          <>
            <Logo size={72} />
            <h2>The auction has ended</h2>
            <p className="mut" style={{ maxWidth: 420, margin: '0 auto 16px' }}>Closed on <b>{new Date(closedAt * 1000).toLocaleString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</b>. Go to the Tournament page to view the fixtures and results</p>
            <div className="row" style={{ justifyContent: 'center' }}>
              <button className="pri big" onClick={goTournament}>Go to Tournament ›</button>
              {admin && <button className="big" onClick={() => ask('Reopen the auction? Bidding and selling become possible again.').then(y => y && act({ type: 'reopenAuction' }))}><I c={LockOpen} s={18} /> Reopen auction</button>}
            </div>
          </>
        ) : !cur ? (
          <>
            <Logo size={72} />
            <h2>Waiting for the next player</h2>
            {admin && (
              <>
                <button className="pri big" onClick={() => act({ type: 'start' })}><I c={Shuffle} s={18} /> Draw random player</button>
                <CallPlayer s={s} act={act} />
                <div className="endrow"><button className="bad" onClick={() => ask('End the auction now? Bidding and selling stop for everyone, and the date and time are shown on this page. You can reopen it from here.').then(y => y && act({ type: 'endAuction' }))}><I c={Flag} /> End auction</button></div>
              </>
            )}
          </>
        ) : (
          <>
            <div className="kicker">On the block</div>
            <PlayerMark p={p} cls="xl" />
            <h2>{p.name}</h2>
            <div className="tags">{Object.entries(p.info).map(([k, v]) => <span className="pill" key={k}><b>{k}:</b> {v}</span>)}</div>
            <div className="price" key={cur.bid}>{inr(cur.team ? cur.bid : s.settings.base)}</div>
            {lead ? <div className="leader" style={{ '--c': col(lead.id) }}><TeamMark t={lead} size={30} /> {lead.name}</div>
              : <div className="mut" style={{ margin: '12px 0 16px' }}>Base price · no bids yet</div>}
            <div className="mut" style={{ marginBottom: 16 }}>Next bid {inr(cur.next)}</div>
            {cur.hist.length > 0 && <BidList bids={[...cur.hist].reverse().map(b => ({ team: b[0], amount: b[1] }))} s={s} col={col} max={6} />}
            {admin && (
              <>
                <div className="bidgrid">
                  {s.teams.map(t => (
                    <button key={t.id} style={{ '--c': col(t.id) }} disabled={cur.team === t.id || cur.next > t.purse} title={inr(t.purse) + ' left'} onClick={() => act({ type: 'bid', team: t.id })}>
                      <TeamMark t={t} size={20} /> <b>{t.name}</b></button>
                  ))}
                </div>
                <JumpBid s={s} cur={cur} act={act} />
                <div className="row" style={{ justifyContent: 'center' }}>
                  <button className="ok big" disabled={!cur.team} onClick={() => act({ type: 'sold' })}><I c={Gavel} s={18} /> Sold</button>
                  <button className="bad big" onClick={() => act({ type: 'unsold' })}>Unsold</button>
                  <button onClick={() => act({ type: 'undo' })}><I c={Undo2} /> Undo bid</button>
                  <button onClick={() => act({ type: 'withdraw' })}>Back to pool</button>
                </div>
                <div style={{ maxWidth: 560, margin: '16px auto 0' }}><UnsoldRow p={p} s={s} act={act} label="Sell directly (team + any amount)" /></div>
              </>
            )}
          </>
        )}
      </div>
      <HighestBids s={s} col={col} />
      <UnsoldList s={s} act={act} admin={admin && !closed} />
      <h3>Team purses</h3>
      <div className="grid">
        {s.teams.map(t => (
          <div key={t.id} className={'card tc' + (me && t.id === me.id ? ' me' : '')} style={{ '--c': col(t.id) }}>
            <TeamMark t={t} size={30} /> <b>{t.name}</b> <span className="mut">· {t.captain}</span>
            <div className="purse">{inr(t.purse)}</div>
            <div className="bar" style={{ '--c': col(t.id) }}><i style={{ width: (t.purse / Math.max(maxP, 2000000)) * 100 + '%' }} /></div>
            <div className="mut">{t.squad} {t.squad === 1 ? 'player' : 'players'} bought · spent {inr(s.players.filter(p => p.team === t.id).reduce((a, p) => a + p.price, 0))}</div>
            <table style={{ marginTop: 8 }}><tbody>
              {s.players.filter(p => p.team === t.id).map(p => <tr key={p.id}><td>{p.name}</td><td className="num">{inr(p.price)}</td></tr>)}
            </tbody></table>
          </div>
        ))}
      </div>
      <h3>Live log {admin && s.log.length > 0 && <button style={{ marginLeft: 12 }} onClick={() => ask('Clear the live log? Sales, purses and results stay as they are.').then(y => y && act({ type: 'clearLog' }))}>Clear log</button>}</h3>
      <div className="card log">{!s.log.length && <span className="mut">Nothing yet. Activity appears here as the auction runs</span>}{[...s.log].reverse().map((l, i) => <div key={i}><span className="mut">{new Date(l.t * 1000).toLocaleTimeString()}</span> {fmtLog(l.m)}</div>)}</div>
    </>
  )
}

// a team goes straight to an amount (it must be one the normal bid steps reach); the server checks and names the nearest valid step
function JumpBid({ s, cur, act }) {
  const [team, setTeam] = useState(''), [amt, setAmt] = useState('')
  return (
    <div className="row" style={{ justifyContent: 'center', margin: '4px 0 16px' }}>
      <select value={team} onChange={e => setTeam(e.target.value)} aria-label="Team">
        <option value="">Jump bid by…</option>{s.teams.filter(t => t.id !== cur.team).map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
      </select>
      <input type="number" placeholder="Amount" value={amt} onChange={e => setAmt(e.target.value)} style={{ width: 130 }} />
      {amt && <span className="mut">= {inr(amt)}</span>}
      <button disabled={!team || !amt} onClick={async () => { if (await act({ type: 'bid', team, amount: +amt })) setAmt('') }}>Bid to this amount</button>
    </div>
  )
}

// the auctioneer calls a chosen player to the block: type to narrow the list, pick, call
function CallPlayer({ s, act }) {
  const [q, setQ] = useState(''), [id, setId] = useState('')
  const can = s.players.filter(p => p.status === 'pool' || (p.status === 'unsold' && !isOut(p))).sort((a, b) => a.name.localeCompare(b.name))
  const list = can.filter(p => (p.name + ' ' + Object.values(p.info).join(' ')).toLowerCase().includes(q.toLowerCase()))
  const pick = list.find(p => p.id === id) || (q && list.length === 1 ? list[0] : null)
  if (!can.length) return null
  return (
    <div className="callrow">
      <label className="search"><I c={Search} /><input placeholder="Find a player" aria-label="Find a player to call" value={q} onChange={e => { setQ(e.target.value); setId('') }} /></label>
      <select value={pick?.id || ''} onChange={e => setId(e.target.value)} aria-label="Player to call">
        <option value="">{list.length ? `Choose a player (${list.length})` : 'No player matches'}</option>
        {list.map(p => <option key={p.id} value={p.id}>{p.name}{p.status === 'unsold' ? ' (unsold once)' : ''}</option>)}
      </select>
      <button disabled={!pick} onClick={async () => { if (await act({ type: 'start', player: pick.id })) { setQ(''); setId('') } }}><I c={Megaphone} /> Call player</button>
    </div>
  )
}

function UnsoldRow({ p, s, act, label }) {
  const [team, setTeam] = useState(''), [price, setPrice] = useState(s.settings.base)
  return (
    <div className="card">
      {label ? <b>{label}</b> : <div className="pcard"><PlayerMark p={p} cls="sm" /><div style={{ flex: 1 }}><div className="nm">{p.name}</div><div className="sub">{Object.values(p.info).slice(0, 3).join(' · ')}</div></div>{isOut(p) && <span className="tag unsold">Unsold twice</span>}</div>}
      <div className="mut" style={{ marginTop: 8 }}>= {inr(price)}</div>
      <div className="row" style={{ marginTop: 12 }}>
        <select value={team} onChange={e => setTeam(e.target.value)}>
          <option value="">Assign to…</option>{s.teams.map(t => <option key={t.id} value={t.id}>{t.name} ({inr(t.purse)})</option>)}
        </select>
        <input type="number" value={price} onChange={e => setPrice(e.target.value)} style={{ width: 110 }} />
        <button className="ok" disabled={!team} onClick={() => act({ type: 'assign', player: p.id, team, price })}>Add</button>
      </div>
    </div>
  )
}

function UnsoldList({ s, act, admin }) {
  const list = s.players.filter(p => p.status === 'unsold')
  if (!list.length) return null
  return (
    <>
      <h3>Unsold players ({list.length}){admin && list.some(p => !isOut(p)) && <button style={{ marginLeft: 12 }} onClick={() => act({ type: 'repool' })}>Send back to pool</button>}</h3>
      {list.some(isOut) && <p className="hint">A player who goes unsold twice stays here and does not return to the auction</p>}
      <div className="grid">
        {list.map(p => admin ? <UnsoldRow key={p.id} p={p} s={s} act={act} /> :
          <div key={p.id} className="card pcard"><PlayerMark p={p} cls="sm" /><div style={{ flex: 1 }}><div className="nm">{p.name}</div><div className="sub">{Object.values(p.info).slice(0, 3).join(' · ')}</div></div>{isOut(p) && <span className="tag unsold">Unsold twice</span>}</div>)}
      </div>
    </>
  )
}

function Players({ s, admin, act, col, goAuction, token }) {
  const [hist, setHist] = useState(null)
  const [f, setF] = useState('all'), [q, setQ] = useState('')
  const hit = p => (f === 'all' || p.status === f) && (p.name + Object.values(p.info).join(' ')).toLowerCase().includes(q.toLowerCase())
  const list = s.players.filter(hit)
  const tm = id => s.teams.find(t => t.id === id)
  return (
    <>
      <div className="row" style={{ marginBottom: 16 }}>
        <label className="search"><I c={Search} /><input placeholder="Search" aria-label="Search players" value={q} onChange={e => setQ(e.target.value)} /></label>
        {['all', 'pool', 'sold', 'unsold'].map(x => <button key={x} className={'seg' + (f === x ? ' on' : '')} onClick={() => setF(x)}>{x[0].toUpperCase() + x.slice(1)}</button>)}
        <span className="mut">{list.length} players</span>
        {admin && s.players.length > 0 && <button className="bad" style={{ marginLeft: 'auto' }} onClick={() => ask(`Remove ALL ${s.players.length} players? Any sales are undone and purses refunded.`).then(y => y && act({ type: 'clearPlayers' }))}><I c={Trash2} /> Remove all players</button>}
      </div>
      {s.players.length > 0 && !list.length && <div className="card mut">No players match your search or filter.</div>}
      {!s.players.length && <div className="card">No players yet. Admin → import the CSV, or put <code>players.csv</code> in the project folder and restart with a fresh state.</div>}
      <div className="grid">
        {list.map(p => {
          const t = tm(p.team)
          return (
            <div key={p.id} className={'card' + (t ? ' tc' : '')} style={t ? { '--c': col(t.id) } : {}}>
              <div className="pcard">
                <PlayerMark p={p} cls="sm" />
                <div style={{ flex: 1 }}><div className="nm">{p.name}</div><div className="sub">{Object.values(p.info).slice(0, 3).join(' · ')}</div></div>
                <span className={'tag ' + p.status}>{isOut(p) && p.status === 'unsold' ? 'Unsold twice' : p.status[0].toUpperCase() + p.status.slice(1)}</span>
              </div>
              <div className="tags" style={{ justifyContent: 'flex-start' }}>{Object.entries(p.info).slice(3).map(([k, v]) => <span key={k} className="pill"><b>{k}:</b> {v}</span>)}</div>
              {t && <div className="soldto"><b>{t.name}</b> · {inr(p.price)}</div>}
              {p.bids > 0 && <div style={{ marginTop: 8 }}><button onClick={() => setHist(p.id)}>Bid history ({p.bids})</button></div>}
              {admin && (
                <div className="row" style={{ marginTop: 8 }}>
                  {p.status !== 'sold' && !isOut(p) && <button onClick={async () => { if (await act({ type: 'start', player: p.id })) goAuction() }}>Put on block</button>}
                  <button className="bad" onClick={() => ask('Delete ' + p.name + '?' + (p.status === 'sold' ? ' The sale will be undone and the price refunded.' : '')).then(y => y && act({ type: 'delPlayer', player: p.id }))}><I c={Trash2} /> Delete</button>
                </div>
              )}
            </div>
          )
        })}
      </div>
      {hist && <BidHistory id={hist} token={token} s={s} col={col} onClose={() => setHist(null)} />}
    </>
  )
}

function Teams({ s, admin, act, col }) {
  return (
    <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill,minmax(300px,1fr))' }}>
      {s.teams.map(t => {
        const ps = s.players.filter(p => p.team === t.id)
        const spent = ps.reduce((a, p) => a + p.price, 0)
        return (
          <div key={t.id} className="card tc" style={{ '--c': col(t.id) }}>
            <div className="pcard"><TeamMark t={t} size={48} /><div><div className="nm" style={{ fontSize: 18 }}>{t.name}</div><div className="sub">Captain: {t.captain}</div></div></div>
            <div className="stats" style={{ margin: '12px 0' }}>
              <div className="stat"><b style={{ fontSize: 18 }}>{inr(t.purse)}</b><span>Left</span></div>
              <div className="stat"><b style={{ fontSize: 18 }}>{inr(spent)}</b><span>Spent</span></div>
              <div className="stat"><b style={{ fontSize: 18 }}>{ps.length}</b><span>Players</span></div>
            </div>
            {!ps.length && <p className="mut">No players bought yet.</p>}
            <table><tbody>
              <tr><td><I c={Crown} /> {t.captain}</td><td className="mut">Captain</td><td /></tr>
              {ps.map(p => (
                <tr key={p.id}><td>{p.name}</td><td>{inr(p.price)}</td>
                  {admin && <td><button className="bad" onClick={() => ask(`Release ${p.name}? Price is refunded.`).then(y => y && act({ type: 'release', player: p.id }))} aria-label="Release player"><I c={X} /></button></td>}</tr>
              ))}
            </tbody></table>
          </div>
        )
      })}
    </div>
  )
}

// ---------------- Tournament: standings, fixtures, playoff graph, format ----------------
// "2026-10-07T14:30" is a wall-clock time in the venue's timezone; no timezone conversion is wanted
const fmtDay = w => new Date(w.slice(0, 10) + 'T12:00').toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
const fmtTime = w => new Date('2000-01-01T' + w.slice(11, 16)).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })
const fmtWhen = w => `${fmtDay(w).replace(/, \d{4}$/, '')}, ${fmtTime(w)}`
const bestOf = n => `best of ${2 * n - 1}`
const Fld = ({ label, children, wide }) => <label className={'fld' + (wide ? ' wide' : '')}><span>{label}</span>{children}</label>
const inrPts = n => (n > 0 ? '+' : '') + n

function ScoreEntry({ k, a, b, sa, sb, act }) {
  const [x, setX] = useState(sa ?? ''), [y, setY] = useState(sb ?? '')
  useEffect(() => { setX(sa ?? ''); setY(sb ?? '') }, [sa, sb])
  return (
    <div className="row" style={{ justifyContent: 'center', marginTop: 8 }}>
      <input type="number" min="0" className="score" value={x} onChange={e => setX(e.target.value)} aria-label={a + ' sets'} />
      <span>-</span>
      <input type="number" min="0" className="score" value={y} onChange={e => setY(e.target.value)} aria-label={b + ' sets'} />
      <button className="pri" disabled={x === '' || y === ''} onClick={() => act({ type: 'setResult', match: k, sa: +x, sb: +y })}>Save</button>
      {sa != null && <button onClick={() => act({ type: 'clearResult', match: k })}>Clear</button>}
    </div>
  )
}

const fmtStamp = t => new Date(t * 1000).toLocaleString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })

function Tournament({ s, act, admin: isAdmin }) {
  const [view, setView] = useState('standings')
  const admin = isAdmin && !s.tournament.endedAt   // once the tournament has ended it is read-only, for the admin too
  const T = s.tournament, st = T.settings, tm = id => s.teams.find(t => t.id === id)
  const Name = ({ id, label }) => id ? <span className="tname"><TeamMark t={tm(id)} size={22} /> {tm(id).name}</span> : <span className="mut">{label}</span>
  const played = T.matches.filter(m => m.sa != null).length
  const whenOf = k => (T.schedule[k]?.when || '').slice(0, 10)
  const fixDays = [...new Set([...T.matches.map(m => m.id), ...T.playoffs.filter(n => whenOf(n.key)).map(n => n.key)].map(whenOf))].sort((x, y) => (x === '') - (y === '') || x.localeCompare(y))
  const subs = [['standings', 'Standings'], ['fixtures', 'Fixtures & results'], ['schedule', 'Schedule'], ['playoffs', 'Qualifier graph'], ['potm', 'Player of the match'], ['format', 'Format']]
  return (
    <>
      {T.endedAt && <div className="card ended"><b>The tournament has ended</b><span className="mut">Closed on {fmtStamp(T.endedAt)}{T.champion ? <> · Champions: <b>{tm(T.champion)?.name}</b></> : null}</span></div>}
      <div className="row" style={{ marginBottom: 16 }}>
        {subs.map(([k, l]) => <button key={k} className={'seg' + (view === k ? ' on' : '')} onClick={() => setView(k)}>{l}</button>)}
        <span className="mut">{T.matches.length ? `${played}/${T.matches.length} league matches played` : 'League not scheduled yet'}</span>
      </div>

      {view === 'standings' && (
        <div className="card">
          {!T.matches.length && <p className="mut">{admin ? 'Create the fixtures in the "Fixtures & results" tab to start the table.' : 'The league has not been scheduled yet.'}</p>}
          <div style={{ overflowX: "auto" }}><table className="std"><thead><tr><th>#</th><th>Team</th><th>P</th><th>W</th><th>L</th><th>Sets W</th><th>Sets L</th><th>Diff</th><th>Pts</th></tr></thead><tbody>
            {T.standings.map((r, i) => (
              <tr key={r.team} className={i < T.qualify ? 'qual' : ''}>
                <td>{i + 1}</td><td><Name id={r.team} /></td><td>{r.p}</td><td>{r.w}</td><td>{r.l}</td><td>{r.sw}</td><td>{r.sl}</td><td>{inrPts(r.diff)}</td><td><b>{r.pts}</b></td>
              </tr>
            ))}
          </tbody></table></div>
          <p className="mut" style={{ marginTop: 12 }}>Highlighted teams (top {T.qualify}) qualify for the playoffs. Points: {st.matchWin} per match won, {inrPts(st.setWin)} per set won, {inrPts(st.setLoss)} per set lost. Ties are broken by matches won, then set difference, then sets won.</p>
        </div>
      )}

      {view === 'fixtures' && (
        <>
          {admin && (
            <div className="row" style={{ marginBottom: 12 }}>
              <button className="pri" onClick={async () => { if (!T.matches.length || await ask('Recreate all fixtures? Every saved result will be lost.')) act({ type: 'genFixtures' }) }}>{T.matches.length ? 'Recreate fixtures' : 'Create round-robin fixtures'}</button>
              {T.matches.length > 0 && <button className="bad" onClick={async () => { if (await ask('Reset the whole tournament (fixtures, results and playoffs)?')) act({ type: 'resetTournament' }) }}>Reset tournament</button>}
            </div>
          )}
          {!T.matches.length && <div className="card mut">No fixtures yet.</div>}
          {fixDays.map(d => (
            <div key={d || 'none'}>
              <h3>{d ? fmtDay(d + 'T00:00') : 'Not scheduled yet'}{admin && d && <PushDay d={d} T={T} act={act} />}</h3>
              <div className="grid">
                {T.matches.filter(m => whenOf(m.id) === d).map(m => <MatchCard key={m.id} m={m} Name={Name} admin={admin} act={act} sched={T.schedule[m.id]} all={T.matches} tm={tm} potm={T.potm[m.id]} s={s} live={T.live[m.id]} sets={T.sets[m.id]} maxSets={2 * st.setsToWin - 1} />)}
                {d && T.playoffs.filter(n => whenOf(n.key) === d).map(n => <KnockoutCard key={n.key} n={n} Name={Name} admin={admin} act={act} sched={T.schedule[n.key]} tm={tm} potm={T.potm[n.key]} s={s} live={T.live[n.key]} sets={T.sets[n.key]} />)}
              </div>
            </div>
          ))}
        </>
      )}

      {view === 'potm' && <PotmBoard T={T} s={s} Name={Name} />}

      {view === 'schedule' && <Schedule T={T} Name={Name} admin={admin} act={act} tm={tm} />}

      {view === 'playoffs' && <Bracket T={T} Name={Name} admin={admin} act={act} tm={tm} s={s} />}

      {view === 'format' && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Tournament format</h3>
          <ol className="fmt">
            <li><b>League stage.</b> Single round robin: all {s.teams.length} teams play each other once ({s.teams.length * (s.teams.length - 1) / 2} matches in {s.teams.length - 1} rounds). Each match is {bestOf(st.setsToWin)} sets (first to {st.setsToWin}), every set played to {st.leagueSetPoints} points.</li>
            <li><b>Points.</b> {st.matchWin} points for winning a match, {inrPts(st.setWin)} for every set won and {inrPts(st.setLoss)} for every set lost (so points can go below zero). Example: a {st.setsToWin}-0 win earns {st.matchWin + st.setWin * st.setsToWin} points and the loser gets {inrPts(st.setLoss * st.setsToWin)}.</li>
            <li><b>Bye.</b> The team given a bye wins without playing and earns {st.matchWin} points, with no set points. The other team gets {inrPts(st.byeLoss)} points and a loss, with no set points either.</li>
            <li><b>Table order.</b> Points, then matches won, then set difference, then sets won.</li>
            <li><b>Playoffs: the top {T.qualify} qualify.</b> {T.format === 'ipl' ? 'Qualifier 1: 1st v 2nd. Eliminator: 3rd v 4th. Qualifier 2: loser of Qualifier 1 v winner of the Eliminator. Final: winner of Qualifier 1 v winner of Qualifier 2.'
              : T.format === 'semis' ? 'Semi-final 1: 1st v 4th. Semi-final 2: 2nd v 3rd. Final: the two semi-final winners.' : 'The top two teams play the Final.'}</li>
            <li><b>Knockout format.</b> Every knockout set is played to {st.knockoutSetPoints} points. {T.playoffs.map(n => `${n.label}: ${bestOf(n.setsToWin)}.`).join(' ')}</li>
            {T.format === 'ipl' && <li><b>Second chance.</b> The top two teams get two lives: losing Qualifier 1 still leaves Qualifier 2. The loser of the Eliminator and of Qualifier 2 are out.</li>}
          </ol>
          {admin && <TournamentSettings st={st} T={T} act={act} />}
        </div>
      )}
    </>
  )
}

// the day did not happen: its unplayed league matches move to the next day (the server keeps played matches and knockouts where they are)
function PushDay({ d, T, act }) {
  const mine = T.matches.filter(m => (T.schedule[m.id]?.when || '').startsWith(d)), unplayed = mine.filter(m => m.sa == null).length
  const next = new Date(d + 'T12:00'); next.setDate(next.getDate() + 1)
  const nextDay = next.toISOString().slice(0, 10)
  const move = async () => {
    const n = await ask(`How many matches from the start of ${fmtDay(d + 'T00:00')} should move? (1 to ${mine.length})`, String(mine.length))
    const to = n && await ask('Move them to which day? (year-month-day, e.g. 2026-10-09)', d)
    if (n && to) act({ type: 'moveFirst', date: d, count: +n, to })
  }
  return (
    <>
      {unplayed > 0 && <button style={{ marginLeft: 12, fontSize: 13 }} onClick={async () => { if (await ask(`Push the ${unplayed} unplayed ${unplayed === 1 ? 'match' : 'matches'} of ${fmtDay(d + 'T00:00')} to ${fmtDay(nextDay + 'T00:00')}? That day's own matches move later to make room.`)) act({ type: 'postponeDay', date: d }) }}>Push unplayed to next day ›</button>}
      {mine.length > 0 && <button style={{ marginLeft: 8, fontSize: 13 }} onClick={move}>Move to another day…</button>}
    </>
  )
}

function ScheduleRow({ it, Name, admin, act, all }) {
  const [when, setWhen] = useState(it.when || ''), [more, setMore] = useState(false), [mins, setMins] = useState(30), [other, setOther] = useState('')
  useEffect(() => { setWhen(it.when || '') }, [it.when])
  const done = it.sa != null
  const [unlocked, setUnlocked] = useState(false)
  useEffect(() => setUnlocked(false), [it.sa, it.sb, it.when])
  const can = admin && (!done || unlocked)
  return (
    <div className="card sched">
      <div className="mut" style={{ fontSize: 12 }}>{it.title}{it.when && ` · ${fmtTime(it.when)}`}</div>
      <div className="row" style={{ gap: 12, margin: '4px 0' }}>
        <Name id={it.a} label={it.aLabel} /><b>{it.bye ? 'Bye' : done ? `${it.sa} - ${it.sb}` : 'v'}</b><Name id={it.b} label={it.bLabel} />
      </div>
      {it.potm && <div className="potm"><I c={Star} /> Player of the match: <b>{it.potm}</b></div>}
      {admin && done && (unlocked
        ? <div className="row" style={{ marginTop: 8 }}><button onClick={() => setUnlocked(false)}><I c={Lock} /> Lock again</button></div>
        : <div className="row lockbar"><span className="mut"><I c={Lock} /> Saved and locked</span><button onClick={() => setUnlocked(true)}>Unlock to edit</button></div>)}
      {can && (
        <div className="row" style={{ marginTop: 8 }}>
          <input type="datetime-local" value={when} onChange={e => setWhen(e.target.value)} />
          <button className="pri" onClick={() => act({ type: 'setSchedule', match: it.key, when })}>Save</button>
          {it.when && <button onClick={() => act({ type: 'setSchedule', match: it.key, when: '' })}>Clear</button>}
          <button onClick={() => setMore(!more)}>{more ? 'Hide move options' : <><I c={ArrowLeftRight} /> Move</>}</button>
        </div>
      )}
      {can && more && (
        <div className="movebox">
          <div className="row">
            <span className="mut">This match:</span>
            {[['−1 day', -1440], ['−30 min', -30], ['+30 min', 30], ['+1 day', 1440]].map(([l, v]) => <button key={l} disabled={!it.when} onClick={() => act({ type: 'shiftSchedule', match: it.key, minutes: v })}>{l}</button>)}
          </div>
          <div className="row">
            <span className="mut">This and all later matches:</span>
            <input type="number" min="1" value={mins} onChange={e => setMins(e.target.value)} style={{ width: 80 }} /><span className="mut">min</span>
            <button disabled={!it.when} onClick={() => act({ type: 'shiftSchedule', match: it.key, minutes: Math.abs(+mins), cascade: true })}>Delay</button>
            <button disabled={!it.when} onClick={() => act({ type: 'shiftSchedule', match: it.key, minutes: -Math.abs(+mins), cascade: true })}>Bring forward</button>
          </div>
          <div className="row">
            <span className="mut">Swap slot with:</span>
            <select value={other} onChange={e => setOther(e.target.value)} style={{ maxWidth: 230 }}>
              <option value="">Choose a match…</option>
              {all.filter(x => x.key !== it.key).map(x => <option key={x.key} value={x.key}>{x.text}{x.when ? ' · ' + fmtWhen(x.when) : ''}</option>)}
            </select>
            <button disabled={!other} onClick={() => { act({ type: 'swapSchedule', match: it.key, other }); setOther('') }}>Swap</button>
          </div>
        </div>
      )}
    </div>
  )
}

function Schedule({ T, Name, admin, act, tm }) {
  const [pf, setPf] = useState({ date: '', count: 3, gap: 24, until: '21:00', closeGap: true })
  const [f, setF] = useState({ date: '2026-10-08', time: '17:00', gap: 24, perDay: 10, playoffs: true, pDate: '2026-10-11', pTime: '16:00', pGap: '100,65,100' })
  const items = [
    ...T.matches.map(m => ({ key: m.id, title: `League · Match ${m.no}`, a: m.a, b: m.b, sa: m.sa, sb: m.sb, bye: m.bye })),
    ...T.playoffs.map(n => ({ key: n.key, title: n.label, a: n.a, b: n.b, aLabel: n.aLabel, bLabel: n.bLabel, sa: n.sa, sb: n.sb })),
  ].map(i => ({ ...i, ...(T.schedule[i.key] || {}), potm: T.potm[i.key] }))
  const nm = (id, label) => (id ? tm(id).name : label)
  const all = items.map(i => ({ key: i.key, when: i.when, text: `${i.title}: ${nm(i.a, i.aLabel)} v ${nm(i.b, i.bLabel)}` }))
  const leagueDays = [...new Set(items.filter(i => i.when && /^L/.test(i.key)).map(i => i.when.slice(0, 10)))].sort()
  const dated = items.filter(i => i.when).sort((x, y) => x.when.localeCompare(y.when))
  const days = [...new Set(dated.map(i => i.when.slice(0, 10)))]
  const open = items.filter(i => !i.when)
  return (
    <>
      {admin && (
        <div className="card panel">
          <b>Auto-fill the schedule</b>
          <p className="hint">Gives every match a time, in order. You can still change any match afterwards.</p>
          <div className="sect">League matches</div>
          <div className="fgrid">
            <Fld label="Start date"><input type="date" value={f.date} onChange={e => setF({ ...f, date: e.target.value })} /></Fld>
            <Fld label="First match at"><input type="time" value={f.time} onChange={e => setF({ ...f, time: e.target.value })} /></Fld>
            <Fld label="Minutes per match"><input type="number" value={f.gap} onChange={e => setF({ ...f, gap: e.target.value })} /></Fld>
            <Fld label="Matches per day"><input type="number" value={f.perDay} onChange={e => setF({ ...f, perDay: e.target.value })} /></Fld>
          </div>
          <div className="sect">Knockouts <label className="check inl"><input type="checkbox" checked={f.playoffs} onChange={e => setF({ ...f, playoffs: e.target.checked })} />schedule them too</label></div>
          {f.playoffs && (
            <>
              <div className="fgrid">
                <Fld label="Knockout day"><input type="date" value={f.pDate} onChange={e => setF({ ...f, pDate: e.target.value })} /></Fld>
                <Fld label="First knockout at"><input type="time" value={f.pTime} onChange={e => setF({ ...f, pTime: e.target.value })} /></Fld>
                <Fld label="Minutes to the next one"><input value={f.pGap} onChange={e => setF({ ...f, pGap: e.target.value })} /></Fld>
              </div>
              <p className="hint">Minutes to the next one: each knockout match to the one after it, in the order shown on the Qualifier graph. Leave the day empty to continue straight after the league.</p>
            </>
          )}
          <div className="actions">
            <button className="pri" disabled={!f.date || !T.matches.length} onClick={() => act({ type: 'autoSchedule', date: f.date, time: f.time, gap: f.gap, perDay: f.perDay, playoffs: f.playoffs && f.pDate ? { date: f.pDate, time: f.pTime, gap: f.pGap } : f.playoffs })}>Fill schedule</button>
            {!T.matches.length && <span className="hint">Create the fixtures first.</span>}
          </div>
        </div>
      )}
      {admin && leagueDays.length > 1 && (
        <div className="card panel">
          <b>Running ahead? Pull matches forward</b>
          <p className="hint">Moves the next unplayed league matches into the spare time at the end of a day. Knockouts and played matches never move.</p>
          <div className="fgrid">
            <Fld label="Fill spare time on"><select value={pf.date} onChange={e => setPf({ ...pf, date: e.target.value })}>
              <option value="">Choose a day…</option>{leagueDays.slice(0, -1).map(d => <option key={d} value={d}>{fmtDay(d + 'T00:00')}</option>)}</select></Fld>
            <Fld label="Move up to (matches)"><input type="number" value={pf.count} onChange={e => setPf({ ...pf, count: e.target.value })} /></Fld>
            <Fld label="Minutes per match"><input type="number" value={pf.gap} onChange={e => setPf({ ...pf, gap: e.target.value })} /></Fld>
            <Fld label="Day must end by"><input type="time" value={pf.until} onChange={e => setPf({ ...pf, until: e.target.value })} /></Fld>
          </div>
          <label className="check"><input type="checkbox" checked={pf.closeGap} onChange={e => setPf({ ...pf, closeGap: e.target.checked })} />Next day starts at its usual time again</label>
          <div className="actions"><button className="pri" disabled={!pf.date} onClick={() => act({ type: 'pullForward', ...pf })}>Pull matches forward</button></div>
        </div>
      )}
      {!items.length && <div className="card mut">No matches yet.</div>}
      {days.map(d => (
        <div key={d}>
          <h3>{fmtDay(d + 'T00:00')}{admin && <PushDay d={d} T={T} act={act} />}</h3>
          <div className="grid">{dated.filter(i => i.when.startsWith(d)).map(i => <ScheduleRow key={i.key} it={i} Name={Name} admin={admin} act={act} all={all} />)}</div>
        </div>
      ))}
      {open.length > 0 && (
        <>
          <h3>To be scheduled</h3>
          <div className="grid">{open.map(i => <ScheduleRow key={i.key} it={i} Name={Name} admin={admin} act={act} all={all} />)}</div>
        </>
      )}
    </>
  )
}

// Player of the match: shown to everyone, picked by the admin from the two squads (captain + every player bought) of the teams in that match
// Player of the match leaderboard: awards per player, most first
function PotmBoard({ T, s, Name }) {
  const rows = {}
  Object.entries(T.potm).forEach(([key, name]) => {
    const lg = T.matches.find(m => m.id === key), ko = T.playoffs.find(n => n.key === key)
    const m = lg || ko
    if (!m) return
    const teamId = [m.a, m.b].find(id => id && (s.players.some(p => p.team === id && p.name === name) || s.teams.find(t => t.id === id)?.captain === name))
    const r = rows[name] ||= { name, team: teamId, matches: [], order: 0 }
    r.team = r.team || teamId
    r.matches.push(lg ? { label: 'Match ' + lg.no, o: lg.no } : { label: ko.label, o: 100 + T.playoffs.indexOf(ko) })
  })
  const list = Object.values(rows).sort((x, y) => y.matches.length - x.matches.length || Math.min(...x.matches.map(a => a.o)) - Math.min(...y.matches.map(a => a.o)) || x.name.localeCompare(y.name))
  const total = list.reduce((n, r) => n + r.matches.length, 0)
  const medal = i => i + 1
  if (!list.length) return <div className="card mut">No player of the match has been chosen yet. It appears here as the admin picks one for each match.</div>
  let rank = 0
  return (
    <div className="card">
      <p className="mut" style={{ marginTop: 0 }}>{total} award{total === 1 ? '' : 's'} so far across {list.length} player{list.length === 1 ? '' : 's'}. Players with the same number of awards share a place; the earlier winner is listed first.</p>
      <div style={{ overflowX: 'auto' }}>
        <table className="std potmtable"><thead><tr><th>#</th><th>Player</th><th>Team</th><th>Awards</th><th>Matches</th></tr></thead><tbody>
          {list.map((r, i) => {
            if (i === 0 || r.matches.length !== list[i - 1].matches.length) rank = i
            const pl = s.players.find(p => p.name === r.name), t = s.teams.find(x => x.id === r.team)
            return (
              <tr key={r.name}>
                <td>{medal(rank)}</td>
                <td><span className="tname">{pl ? <PlayerMark p={pl} cls="sm" /> : <Avatar name={r.name} cls="sm" size={28} />} <b>{r.name}</b></span></td>
                <td>{t ? <Name id={t.id} /> : <span className="mut">-</span>}</td>
                <td><b className="num">{r.matches.length}</b></td>
                <td style={{ textAlign: 'left' }}>{r.matches.sort((a, b) => a.o - b.o).map(m => <span key={m.label} className="pill" style={{ marginRight: 4 }}>{m.label}</span>)}</td>
              </tr>
            )
          })}
        </tbody></table>
      </div>
    </div>
  )
}

function PotmEntry({ k, a, b, value, s, act }) {
  const groups = [a, b].map(id => {
    const t = s.teams.find(x => x.id === id)
    return t && { team: t.name, names: [...new Set([t.captain, ...s.players.filter(p => p.team === id).map(p => p.name)])] }
  }).filter(Boolean)
  const known = groups.some(g => g.names.includes(value))
  return (
    <div className="row" style={{ marginTop: 8 }}>
      <select value={value || ''} onChange={e => act({ type: 'setPotm', match: k, name: e.target.value })} style={{ flex: 1, minWidth: 0 }} aria-label="Player of the match">
        <option value="">Player of the match</option>
        {value && !known && <option value={value}>{value}</option>}
        {groups.map(g => <optgroup key={g.team} label={g.team}>{g.names.map(n => <option key={n} value={n}>{n}</option>)}</optgroup>)}
      </select>
    </div>
  )
}

function MatchCard({ m, Name, admin, act, sched, all, tm, potm, s, live, sets, maxSets }) {
  const done = m.sa != null
  const [other, setOther] = useState('')
  return (
    <div className="card match">
      <div className="mut" style={{ fontSize: 12, marginBottom: 8 }}><b>Match {m.no}</b>{sched?.when && ` · ${fmtTime(sched.when)}`}{live && <LiveBadge live={live} />}</div>
      <div className="mrow"><Name id={m.a} /><b className={done && m.sa > m.sb ? 'win' : ''}>{m.bye ? (m.sa > m.sb ? 'W' : '–') : done ? m.sa : live ? setWins(live)[0] : '-'}</b></div>
      <div className="mrow"><Name id={m.b} /><b className={done && m.sb > m.sa ? 'win' : ''}>{m.bye ? (m.sb > m.sa ? 'W' : '–') : done ? m.sb : live ? setWins(live)[1] : '-'}</b></div>
      <SetScores live={live} sets={sets} />
      <div className="mut" style={{ fontSize: 12, marginTop: 8 }}>{m.bye ? 'Bye · won without playing' : done ? 'Final' : live ? (live.paused ? 'Paused' : 'In play') : 'Upcoming'}</div>
      {potm && <div className="potm"><I c={Star} /> Player of the match: <b>{potm}</b></div>}
      {admin && !done && <LiveControls k={m.id} a={tm(m.a).name} b={tm(m.b).name} live={live} act={act} />}
      {admin && (
        <Lockable locked={done} deps={[m.sa, m.sb, potm, JSON.stringify(sets)]}>
          {!live && <SetScoreEntry k={m.id} a={tm(m.a).name} b={tm(m.b).name} sets={sets} maxSets={maxSets} act={act} />}
          <ScoreEntry k={m.id} a="Team A" b="Team B" sa={m.sa} sb={m.sb} act={act} />
          <div className="row byerow">
            <span className="mut">Bye (win, no set points):</span>
            {[['a', m.a], ['b', m.b]].map(([side, id]) => <button key={side} disabled={m.bye && (side === 'a') === (m.sa > m.sb)} onClick={() => act({ type: 'setBye', match: m.id, side })}>{tm(id).name}</button>)}
          </div>
          <PotmEntry k={m.id} a={m.a} b={m.b} value={potm} s={s} act={act} />
          <div className="row" style={{ marginTop: 8 }}>
            <select value={other} onChange={e => setOther(e.target.value)} style={{ minWidth: 0, flex: 1 }} aria-label="Swap with">
              <option value="">Swap with…</option>
              {all.filter(x => x.id !== m.id).map(x => <option key={x.id} value={x.id}>Match {x.no}: {tm(x.a).name} v {tm(x.b).name}</option>)}
            </select>
            <button disabled={!other} onClick={() => { act({ type: 'swapSchedule', match: m.id, other }); setOther('') }}>Swap</button>
          </div>
        </Lockable>
      )}
    </div>
  )
}

// a saved match is read-only until the admin unlocks it; it locks again as soon as a change is saved
function Lockable({ locked, deps, children }) {
  const [open, setOpen] = useState(false)
  useEffect(() => setOpen(false), deps)
  if (!locked) return children
  if (!open) return <div className="row lockbar"><span className="mut"><I c={Lock} /> Saved and locked</span><button onClick={() => setOpen(true)}>Unlock to edit</button></div>
  return <>{children}<div className="row" style={{ marginTop: 8 }}><button onClick={() => setOpen(false)}><I c={Lock} /> Lock again</button></div></>
}

// a knockout match shown among the dated fixtures (the full graph is on the Qualifier graph tab)
function KnockoutCard({ n, Name, admin, act, sched, tm, potm, s, live, sets }) {
  return (
    <div className="card match">
      <div className="mut" style={{ fontSize: 12, marginBottom: 8 }}><b>{n.label}</b>{sched?.when && ` · ${fmtTime(sched.when)}`} · {bestOf(n.setsToWin)}{live && <LiveBadge live={live} />}</div>
      <div className={'mrow' + (n.winner && n.winner === n.a ? ' wrow' : '')}><Name id={n.a} label={n.aLabel} /><b>{n.sa ?? (live ? setWins(live)[0] : '-')}</b></div>
      <div className={'mrow' + (n.winner && n.winner === n.b ? ' wrow' : '')}><Name id={n.b} label={n.bLabel} /><b>{n.sb ?? (live ? setWins(live)[1] : '-')}</b></div>
      <SetScores live={live} sets={sets} />
      <div className="mut" style={{ fontSize: 12, marginTop: 8 }}>{n.winner ? 'Final' : live ? (live.paused ? 'Paused' : 'In play') : n.provisional && n.a && n.b ? 'Current table, not final yet' : n.a && n.b ? 'Upcoming' : 'Teams decided after the league'}</div>
      {potm && <div className="potm"><I c={Star} /> Player of the match: <b>{potm}</b></div>}
      {admin && n.a && n.b && !n.provisional && !n.winner && <LiveControls k={n.key} a={tm(n.a).name} b={tm(n.b).name} live={live} act={act} />}
      {admin && n.a && n.b && !n.provisional && (
        <Lockable locked={!!n.winner} deps={[n.sa, n.sb, potm, JSON.stringify(sets)]}>
          {!live && <SetScoreEntry k={n.key} a={tm(n.a).name} b={tm(n.b).name} sets={sets} maxSets={2 * n.setsToWin - 1} act={act} />}
          <ScoreEntry k={n.key} a={tm(n.a).name} b={tm(n.b).name} sa={n.sa} sb={n.sb} act={act} />
          <PotmEntry k={n.key} a={n.a} b={n.b} value={potm} s={s} act={act} />
        </Lockable>
      )}
    </div>
  )
}

// live set scoring: the admin adds points as they happen; everyone sees the current set, finished sets and sets won
const setWins = live => [live.sets.filter(x => x[0] > x[1]).length, live.sets.filter(x => x[1] > x[0]).length]

function SetScores({ live, sets }) {
  const done = live ? live.sets : sets
  if (!live && !(sets && sets.length)) return null
  return (
    <div className="setline">
      {done.map((x, i) => <span key={i} className="setchip"><small>Set {i + 1}</small> {x[0]}–{x[1]}</span>)}
      {live && <span className="setchip now"><small>Set {live.sets.length + 1}</small> <b>{live.cur[0]}–{live.cur[1]}</b></span>}
    </div>
  )
}

// every set typed in directly (for a match that was not scored live, or to correct one that has ended): sets won are worked out and the result saved
function SetScoreEntry({ k, a, b, sets, maxSets, act }) {
  const blank = () => Array.from({ length: maxSets }, (_, i) => (sets && sets[i]) ? [String(sets[i][0]), String(sets[i][1])] : ['', ''])
  const [rows, setRows] = useState(blank)
  useEffect(() => setRows(blank()), [JSON.stringify(sets), maxSets])
  const filled = rows.filter(r => r[0] !== '' && r[1] !== '')
  return (
    <details className="setentry">
      <summary>Enter set scores</summary>
      <p className="hint">Points of each set, in order. Sets won and the result are worked out and saved.</p>
      {rows.map((r, i) => (
        <div className="row" key={i} style={{ marginBottom: 4 }}>
          <span className="mut" style={{ width: 42 }}>Set {i + 1}</span>
          <input type="number" min="0" max="99" placeholder={a} aria-label={`Set ${i + 1} ${a}`} value={r[0]} onChange={e => setRows(rows.map((x, j) => j === i ? [e.target.value, x[1]] : x))} style={{ width: 66 }} />
          <span>–</span>
          <input type="number" min="0" max="99" placeholder={b} aria-label={`Set ${i + 1} ${b}`} value={r[1]} onChange={e => setRows(rows.map((x, j) => j === i ? [x[0], e.target.value] : x))} style={{ width: 66 }} />
        </div>
      ))}
      <button className="pri" disabled={!filled.length} onClick={() => act({ type: 'setScores', match: k, sets: filled.map(r => [+r[0], +r[1]]) })}>Save result</button>
    </details>
  )
}

function LiveBadge({ live }) {
  return live.paused ? <span className="livebadge paused"><I c={Pause} /> Paused</span> : <span className="livebadge"><i className="dot" />Live</span>
}

function LiveControls({ k, a, b, live, act }) {
  if (!live) return <div className="row" style={{ marginTop: 8 }}><button onClick={() => act({ type: 'livePoint', match: k, side: 'a', delta: 0 })}><I c={Play} /> Start live scoring</button></div>
  const pt = (side, delta) => act({ type: 'livePoint', match: k, side, delta })
  const Side = ({ side, name }) => (
    <div className="livecol"><span className="livename">{name}</span>
      <div className="row"><button disabled={live.paused} onClick={() => pt(side, -1)} aria-label={'Take a point off ' + name}>−</button><input key={live.cur[side === 'a' ? 0 : 1]} disabled={live.paused} className="lptsin" type="number" min="0" max="99" defaultValue={live.cur[side === 'a' ? 0 : 1]} aria-label={'Points for ' + name}
          onKeyDown={e => e.key === 'Enter' && e.currentTarget.blur()}
          onBlur={e => { const v = e.target.value; if (v !== '' && +v !== live.cur[side === 'a' ? 0 : 1]) act({ type: 'liveSetPoints', match: k, a: side === 'a' ? +v : live.cur[0], b: side === 'b' ? +v : live.cur[1] }) }} /><button className="pri" disabled={live.paused} onClick={() => pt(side, 1)} aria-label={'Point to ' + name}>+1</button></div></div>
  )
  return (
    <div className="livectl">
      <div className="livegrid"><Side side="a" name={a} /><Side side="b" name={b} /></div>
      <div className="row" style={{ marginTop: 8 }}>
        <button className="ok" disabled={live.paused || live.cur[0] === live.cur[1]} onClick={() => act({ type: 'liveEndSet', match: k })}>End set {live.sets.length + 1}</button>
        <button disabled={live.paused || !live.sets.length} onClick={() => act({ type: 'liveUndoSet', match: k })}><I c={Undo2} /> Reopen set</button>
        <button onClick={() => act({ type: 'livePause', match: k, on: !live.paused })}>{live.paused ? <><I c={Play} /> Resume</> : <><I c={Pause} /> Pause</>}</button>
        <button className="bad" onClick={() => act({ type: 'liveStop', match: k })}>Stop</button>
      </div>
    </div>
  )
}

function TournamentSettings({ st, T, act }) {
  const [f, setF] = useState(st)
  useEffect(() => setF(st), [st])
  return (
    <div className="panel" style={{ marginTop: 16 }}>
      <b>Admin: scoring rules</b>
      <p className="hint">The table updates as soon as you save.</p>
      <div className="sect">Table points</div>
      <div className="fgrid">
        <Fld label="Per match won"><input type="number" value={f.matchWin} onChange={e => setF({ ...f, matchWin: e.target.value })} /></Fld>
        <Fld label="Per set won"><input type="number" value={f.setWin} onChange={e => setF({ ...f, setWin: e.target.value })} /></Fld>
        <Fld label="Per set lost (use a minus)"><input type="number" value={f.setLoss} onChange={e => setF({ ...f, setLoss: e.target.value })} /></Fld>
        <Fld label="Losing to a bye (use a minus)"><input type="number" value={f.byeLoss} onChange={e => setF({ ...f, byeLoss: e.target.value })} /></Fld>
      </div>
      <div className="sect">League matches</div>
      <div className="fgrid">
        <Fld label="Sets to win (2 = best of 3)"><input type="number" value={f.setsToWin} onChange={e => setF({ ...f, setsToWin: e.target.value })} /></Fld>
        <Fld label="Points per set"><input type="number" value={f.leagueSetPoints} onChange={e => setF({ ...f, leagueSetPoints: e.target.value })} /></Fld>
      </div>
      <div className="sect">Playoff format</div>
      <div className="fgrid one">
        <Fld label="Playoff format"><select value={f.format} onChange={e => setF({ ...f, format: e.target.value })}>
          <option value="ipl">Top 4 · Qualifier 1, Eliminator, Qualifier 2, Final</option>
          <option value="semis">Top 4 · two Semi-finals and a Final</option>
          <option value="final">Top 2 · straight Final</option>
        </select></Fld>
      </div>
      {T.standings.length < 4 && <p className="hint">With fewer than 4 teams the league always ends in a straight Final.</p>}
      <p className="hint">Changing the format clears any playoff results already entered.</p>
      <div className="sect">Knockouts</div>
      <div className="fgrid">
        <Fld label="Points per set"><input type="number" value={f.knockoutSetPoints} onChange={e => setF({ ...f, knockoutSetPoints: e.target.value })} /></Fld>
      </div>
      <p className="hint">Sets to win for each match: 2 = best of 3, 3 = best of 5.</p>
      <div className="fgrid">
        {T.playoffs.map(n => [n.key, n.label]).map(([k, l]) => (
          <Fld key={k} label={l}><input type="number" value={f.koSets[k]} onChange={e => setF({ ...f, koSets: { ...f.koSets, [k]: e.target.value } })} /></Fld>
        ))}
      </div>
      <div className="actions"><button className="pri" onClick={() => act({ type: 'tournamentSettings', ...f })}>Save rules</button></div>

    </div>
  )
}

// Qualifier graph, drawn with SVG connectors; the shape follows the format (IPL style, two semi-finals, or a straight Final)
function Bracket({ T, Name, admin, act, tm, s }) {
  const po = Object.fromEntries(T.playoffs.map(n => [n.key, n]))
  const W = 250, H = admin ? 236 : 132, Y2 = H + 60, YF = Y2 / 2   // node size, row of the lower matches, final row
  const fm = T.format, CH = (fm === 'final' ? H : Y2 + H) + 10, CW = fm === 'ipl' ? 910 : fm === 'semis' ? 580 : W   // canvas height and width
  const pos = fm === 'ipl' ? { q1: [0, 0], elim: [0, Y2], q2: [330, Y2], final: [660, YF] } : fm === 'semis' ? { q1: [0, 0], elim: [0, Y2], final: [330, YF] } : { final: [0, 0] }
  const line = (d, dash) => <path d={d} fill="none" stroke="var(--acc)" strokeWidth="2" strokeDasharray={dash ? '6 5' : undefined} opacity=".75" />
  const champ = T.champion && tm(T.champion)
  return (
    <>
      {champ && <div className="card" style={{ textAlign: 'center', marginBottom: 16, borderColor: 'var(--acc)' }}><div className="label">Champions</div><h2 style={{ margin: '8px 0' }}><TeamMark t={champ} size={44} /> {champ.name}</h2></div>}
      {!T.leagueDone && <div className="card mut" style={{ marginBottom: 16 }}>{T.playoffs.some(n => n.provisional) ? `Teams shown are the current top ${T.qualify} of the points table and update after every league match.` : 'The playoff teams come from the points table once league matches are played.'} They are final when all league matches are finished ({T.matches.filter(m => m.sa != null).length}/{T.matches.length || 0} played).</div>}
      <div className="bracketwrap">
        <div className="bracket" style={{ width: CW, height: CH }}>
          <svg width={CW} height={CH} style={{ position: 'absolute', inset: 0 }}>
            {fm === 'ipl' && <>
              {line(`M${W},${H / 2} H610 V${YF + H / 2} H660`)}
              {line(`M${W / 2},${H} V${H + 30} H455 V${Y2}`, true)}
              {line(`M${W},${Y2 + H / 2} H330`)}
              {line(`M${330 + W},${Y2 + H / 2} H620 V${YF + H / 2}`)}
            </>}
            {fm === 'semis' && <>
              {line(`M${W},${H / 2} H295 V${YF + H / 2} H330`)}
              {line(`M${W},${Y2 + H / 2} H295 V${YF + H / 2}`)}
            </>}
          </svg>
          {T.playoffs.map(n => (
            <div key={n.key} className={'bnode' + (n.key === 'final' ? ' final' : '')} style={{ left: pos[n.key][0], top: pos[n.key][1], width: W, height: H }}>
              <div className="blabel">{n.label} · {bestOf(n.setsToWin)}{n.provisional && n.a && ' · current table'}</div>
              <div className={'mrow' + (n.winner && n.winner === n.a ? ' wrow' : '')}><Name id={n.a} label={n.aLabel} /><b>{n.sa ?? '-'}</b></div>
              <div className={'mrow' + (n.winner && n.winner === n.b ? ' wrow' : '')}><Name id={n.b} label={n.bLabel} /><b>{n.sb ?? '-'}</b></div>
              {T.potm[n.key] && <div className="potm"><I c={Star} /> <b>{T.potm[n.key]}</b></div>}
              {admin && n.a && n.b && !n.provisional && <ScoreEntry k={n.key} a={tm(n.a).name} b={tm(n.b).name} sa={n.sa} sb={n.sb} act={act} />}
              {admin && n.a && n.b && !n.provisional && <PotmEntry k={n.key} a={n.a} b={n.b} value={T.potm[n.key]} s={s} act={act} />}
            </div>
          ))}
        </div>
      </div>
      <p className="mut" style={{ marginTop: 12 }}>Solid line: winner moves on.{fm === 'ipl' && ' Dashed line: the Qualifier 1 loser plays Qualifier 2.'}</p>
    </>
  )
}

function Admin({ s, act, token, toast, logout }) {
  const delEvent = async () => {
    const pass = await ask(`Delete ${s.event.name} for good? Its players, bids, purses, results and schedule are removed and cannot be brought back. Enter the admin password to confirm.`, '', 'password')
    if (!pass) return
    try { await post('/api/event/delete', { token, pass }); logout() } catch (x) { toast({ ok: false, m: x.message }) }
  }
  const [csv, setCsv] = useState(''), [name, setName] = useState(''), [link, setLink] = useState(() => { try { return localStorage.svlSheet || '' } catch { return '' } })
  const [tiers, setTiers] = useState(s.settings.tiers.map(t => [...t])), [tn, setTn] = useState(''), [tc, setTc] = useState('')
  const num = v => (v === '' ? null : +v)
  const upload = async e => {
    const f = e.target.files[0]; e.target.value = ''; if (!f) return
    if (/\.xlsx?$/i.test(f.name)) { // Excel: send as base64, the server picks the responses sheet and cleans it
      const bytes = new Uint8Array(await f.arrayBuffer()); let bin = ''; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
      await act({ type: 'import', xlsx: btoa(bin) })
    } else await act({ type: 'import', csv: await f.text() })
  }
  const edit = async (t, k) => { const v = await ask('New ' + k, String(t[k])); if (v) act({ type: 'team', id: t.id, [k]: v }) }
  return (
    <>
      <h3>Import players</h3>
      <div className="card panel">
        <p className="hint">Duplicates, headings and private columns (email, phone, PRN) are skipped automatically. Import again any time to add new registrations</p>
        <p className="tip">For player photos, share the registration sheet <b>and</b> the form's photo folder as <b>"Anyone with the link"</b></p>
        <div className="imports">
          <div className="impcol">
            <Fld label="1 · Google Sheet link"><span className="pair"><input placeholder="https://docs.google.com/spreadsheets/d/…" value={link} onChange={e => { setLink(e.target.value); try { localStorage.svlSheet = e.target.value } catch {} }} />
              <button className="pri" disabled={!link} onClick={() => act({ type: 'import', url: link })}>Import</button></span></Fld>
            <Fld label="2 · Excel or CSV file"><input type="file" accept=".xlsx,.xls,.csv" onChange={upload} /></Fld>
          </div>
          <div className="impcol">
            <Fld label="3 · Paste CSV text"><textarea value={csv} onChange={e => setCsv(e.target.value)} /></Fld>
            <div className="actions"><button className="pri" disabled={!csv} onClick={() => { act({ type: 'import', csv }); setCsv('') }}>Import pasted text</button></div>
          </div>
        </div>
      </div>
      <h3>Players</h3>
      <div className="card panel">
        <div className="imports">
          <div className="impcol">
            <Fld label="Add one player"><span className="pair"><input placeholder="Player name" value={name} onChange={e => setName(e.target.value)} />
              <button disabled={!name} onClick={() => { act({ type: 'addPlayer', name }); setName('') }}>Add player</button></span></Fld>
          </div>
          <div className="impcol">
            <div className="fld"><span>Unsold players</span>
              <div className="actions"><button disabled={!s.players.some(p => p.status === 'unsold' && !isOut(p))} onClick={() => act({ type: 'repool' })}>Move unsold back to pool</button></div></div>
            <p className="hint">Players who went unsold twice stay unsold</p>
          </div>
        </div>
      </div>
      <h3>Bid rules</h3>
      <div className="card panel">
        <div className="fgrid">
          <Fld label="Base price"><input type="number" defaultValue={s.settings.base} onBlur={e => act({ type: 'settings', base: e.target.value })} /></Fld>
          <Fld label="Max squad (0 = no limit)"><input type="number" defaultValue={s.settings.maxSquad} onBlur={e => act({ type: 'settings', maxSquad: e.target.value })} /></Fld>
        </div>
        <div className="sect">Bid steps</div>
        <p className="hint">Each bid rises by the step while the price is below the limit. Leave the last limit blank for no limit</p>
        <div className="tiers">
          <span className="tlabel">Price below</span><span className="tlabel">Step</span>
          {tiers.map((t, i) => [
            <input key={'l' + i} type="number" aria-label={'Limit ' + (i + 1)} placeholder="No limit" value={t[0] ?? ''} onChange={e => setTiers(tiers.map((x, j) => j === i ? [num(e.target.value), x[1]] : x))} />,
            <input key={'s' + i} type="number" aria-label={'Step ' + (i + 1)} value={t[1]} onChange={e => setTiers(tiers.map((x, j) => j === i ? [x[0], +e.target.value] : x))} />,
          ])}
        </div>
        <div className="actions"><button className="pri" onClick={() => act({ type: 'settings', tiers })}>Save bid steps</button></div>
      </div>
      <h3>Teams and purses</h3>
      <div className="card panel">
        {s.settings.closedAt && <p className="hint">The auction has ended, so purses are locked. Reopen the auction on the Auction page to change one</p>}
        {!s.teams.length && <p className="mut">No teams yet. Add the first one below</p>}
        <div className="teamlist">
        {s.teams.map(t => (
          <div className="teamrow" key={t.id}>
            <TeamMark t={t} size={40} />
            <div className="tfield tfirst"><span className="tlabel">Team</span><b>{t.name}</b><button className="icon" onClick={() => edit(t, 'name')} aria-label={'Edit the name of ' + t.name}><I c={Pencil} /></button></div>
            <div className="tfield"><span className="tlabel">Captain</span><span>{t.captain}</span><button className="icon" onClick={() => edit(t, 'captain')} aria-label={'Edit the captain of ' + t.name}><I c={Pencil} /></button></div>
            <div className="tfield tpurse"><span className="tlabel">Purse</span><span className="num">₹{t.purse.toLocaleString('en-IN')}</span>
              {s.settings.closedAt ? <span className="icon mut" title="The auction has ended, so purses are locked"><I c={Lock} /></span> : <button className="icon" onClick={() => edit(t, 'purse')} aria-label={'Edit the purse of ' + t.name}><I c={Pencil} /></button>}</div>
            <div className="tacts">
              <label className="btnlike">{t.logo ? 'Change logo' : 'Upload logo'}<input type="file" accept="image/*" hidden onChange={async e => { const f = e.target.files[0]; e.target.value = ''; if (f) { try { act({ type: 'team', id: t.id, logo: await shrink(f) }) } catch (x) { ask(x.message) } } }} /></label>
              {t.logo && t.logo.startsWith('/api/') && <button onClick={() => act({ type: 'team', id: t.id, logo: '' })}>Remove logo</button>}
              <button className="bad" onClick={() => ask(`Remove ${t.name}? Its players go back to the pool.`).then(y => y && act({ type: 'removeTeam', id: t.id }))}>Remove team</button>
            </div>
          </div>
        ))}
        </div>
        <div className="sect">Add a team</div>
        <div className="addteam">
          <input placeholder="Team name" aria-label="Team name" value={tn} onChange={e => setTn(e.target.value)} />
          <input placeholder="Captain" aria-label="Captain" value={tc} onChange={e => setTc(e.target.value)} />
          <button className="pri" disabled={!tn || !tc} onClick={() => { act({ type: 'addTeam', name: tn, captain: tc }); setTn(''); setTc('') }}>Add team</button>
        </div>
      </div>
      <h3>Tournament</h3>
      <div className="card panel">
        {(() => {
          const T = s.tournament, played = T.matches.filter(m => m.sa != null).length
          if (T.endedAt) return (
            <>
              <p className="hint">The tournament ended on <b>{fmtStamp(T.endedAt)}</b>. Results, scores and the schedule cannot be changed while it is closed</p>
              <div className="actions"><button onClick={() => ask('Reopen the tournament? Results, scores and the schedule can be changed again.').then(y => y && act({ type: 'reopenTournament' }))}><I c={LockOpen} /> Reopen tournament</button></div>
            </>
          )
          return (
            <>
              <p className="hint">{T.matches.length ? `${played} of ${T.matches.length} league matches played${T.champion ? ' · the Final has been decided' : ''}. Ending the tournament shows everyone the date and time and makes results, scores and the schedule final. You can reopen it here` : 'There are no fixtures yet. Create them under Tournament → Fixtures & results before ending the tournament'}</p>
              <div className="actions"><button className="bad" disabled={!T.matches.length} onClick={async () => {
                const now = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16)
                const v = await ask(`End the tournament?${played < T.matches.length ? ` ${T.matches.length - played} league match${T.matches.length - played === 1 ? ' is' : 'es are'} still unplayed.` : ''}${T.champion ? '' : ' No champion has been decided yet.'} Results, scores and the schedule become final. Everyone sees the date and time below as when it ended; change it if the tournament finished earlier. You can reopen it from here.`, now, 'datetime-local')
                if (v === null) return
                const at = v ? Math.floor(new Date(v).getTime() / 1000) : undefined
                act({ type: 'endTournament', ...(at ? { at } : {}) })
              }}><I c={Flag} /> End tournament</button></div>
            </>
          )
        })()}
      </div>
      <h3>Danger zone</h3>
      <div className="card panel">
        <p className="hint">Each of these asks you to confirm first, and can be taken back with Undo</p>
        <div className="actions">
          <button className="bad" onClick={() => ask(`Remove ALL ${s.players.length} players? Any sales are undone and purses refunded.`).then(y => y && act({ type: 'clearPlayers' }))}>Remove all players</button>
          <button className="bad" onClick={() => ask('Reset ALL sales and purses?').then(y => y && act({ type: 'resetAll' }))}>Reset auction</button>
          <button className="bad" disabled={!s.teams.length} onClick={() => ask(`Remove ALL ${s.teams.length} teams? Every bought player goes back to the pool and the captains' logins stop working.`).then(y => y && act({ type: 'removeAllTeams' }))}>Remove all teams</button>
        </div>
      </div>
      <h3>This event</h3>
      <div className="card panel">
        <p className="hint">Renaming changes only the name shown. Logins and spectator links keep working</p>
        <div className="actions"><button onClick={async () => { const v = await ask('New name for this event', s.event.name); v && v !== s.event.name && act({ type: 'renameEvent', name: v }) }}><I c={Pencil} /> Rename {s.event.name}</button></div>
        <div className="sect">Delete event</div>
        <p className="hint">Removes {s.event.name} completely, for everybody. Other events are not touched. This cannot be undone, not even with Undo</p>
        <div className="actions"><button className="bad" onClick={delEvent}><I c={Trash2} /> Delete {s.event.name}</button></div>
      </div>
    </>
  )
}
