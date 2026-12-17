import { useState } from 'react'
import { api, signIn, employeeLogin, errorMessage } from '../services/api'
import './accounts.css'

export function AccessGate({children}) {
  const [active, setActive] = useState(false)
  const [mode, setMode] = useState('login')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [email, setEmail] = useState('')
  const [registered, setRegistered] = useState(false)
  const signup = mode === 'signup'
  const access = mode === 'key'

  function switchTo(value) {
    setMode(value)
    setError('')
    setRegistered(false)
  }

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    setError('')
    setRegistered(false)
    setBusy(true)
    try {
      if (signup) {
        const {confirm, ...payload} = fields
        if (confirm !== payload.password) return setError('Passwords do not match.')
        await api.post('/auth/signup', payload)
        switchTo('login')
        setRegistered(true)
      } else {
        if (access) await signIn(fields.accessKey.trim())
        else await employeeLogin(fields)
        setActive(true)
      }
    } catch (err) {
      setError(access && err.response?.status === 401 ? 'Invalid or expired access key.' : errorMessage(err))
    } finally { setBusy(false) }
  }

  if (active) return children
  return <main className="access-shell"><section className="card account">
    <div className="account-brand"><span className="brand-mark">Z</span>Z-Reconcile</div>
    <h1>{signup ? 'Employee sign up' : access ? 'Access key sign in' : 'Employee login'}</h1>
    <p>{signup ? 'Use the invitation from your workspace administrator.' : 'Sign in to your financial workspace. Refreshing the page signs you out.'}</p>
    <form key={mode} onSubmit={submit}>
      {access ? <label>Access key<input type="password" name="accessKey" autoComplete="off" required /></label> : <>
        {signup && <label>Full name<input name="name" autoComplete="name" maxLength={100} required /></label>}
        <label>Email<input type="email" name="email" autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} maxLength={200} required /></label>
        {signup && <label>Invitation code<input type="password" name="code" autoComplete="off" required /></label>}
        <label>Password<input type="password" name="password" autoComplete={signup ? 'new-password' : 'current-password'} minLength={signup ? 15 : 1} maxLength={128} required /></label>
        {signup && <><small>Use 15 to 128 characters. A long passphrase works well.</small>
          <label>Confirm password<input type="password" name="confirm" autoComplete="new-password" required /></label></>}
      </>}
      {error && <div role="alert">{error}</div>}
      {registered && <div role="status">Account created. Sign in with your password.</div>}
      <button className="button" disabled={busy}>{busy ? 'Please wait…' : signup ? 'Create account' : 'Sign in'}</button>
    </form>
    <div className="account-links">
      {mode !== 'login' && <button disabled={busy} onClick={() => switchTo('login')}>Employee login</button>}
      {!signup && <button disabled={busy} onClick={() => switchTo('signup')}>Employee sign up</button>}
      {!access && <button disabled={busy} onClick={() => switchTo('key')}>Use access key</button>}
    </div>
  </section></main>
}

export function Invitations() {
  const [invite, setInvite] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function create(event) {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    setBusy(true)
    setInvite(null)
    setError('')
    try {
      const {data} = await api.post('/auth/invitations', fields)
      setInvite({...fields, ...data})
    } catch (err) { setError(errorMessage(err)) }
    finally { setBusy(false) }
  }
  return <section className="card account">
    <h2>Invite an employee</h2>
    <p>Viewers can read financial records and download reports. Reviewers can also decide matches and verify documents.</p>
    <form onSubmit={create}>
      <label>Employee email<input type="email" name="email" maxLength={200} required /></label>
      <label>Workspace role<select name="role"><option value="viewer">Viewer</option><option value="reviewer">Reviewer</option></select></label>
      <button className="button" disabled={busy}>Create invitation</button>
    </form>
    {error && <div role="alert">{error}</div>}
    {invite && <div className="invite-box">
      <b>{invite.email} · {invite.role}</b>
      <p>Share this one-time code privately. No email was sent. The employee should choose Employee sign up and use this email address.</p>
      <label>Invitation code<input readOnly value={invite.code} onFocus={e => e.target.select()} /></label>
      <p>Expires {new Date(invite.expires_at).toLocaleString()}. A new invitation replaces the previous code.</p>
      <button className="button ghost" onClick={() => setInvite(null)}>Hide code</button>
    </div>}
  </section>
}
