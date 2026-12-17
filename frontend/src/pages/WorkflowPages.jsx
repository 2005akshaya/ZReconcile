import { useEffect, useState } from 'react'
import { api, endpoints, identity, socketKey, errorMessage } from '../services/api'
import './workflow-pages.css'

const refreshEvent = 'zreconcile:update'

export function Pager({page, more, move, label}) {
  if (!page && !more) return null
  return <div className="workflow-toolbar" role="group" aria-label={label + ' pages'}>
    <button className="button ghost" disabled={!page} onClick={() => move(page - 1)}>Previous</button>
    <span aria-live="polite">Page {page + 1}</span>
    <button className="button ghost" disabled={!more} onClick={() => move(page + 1)}>Next</button>
  </div>
}

export function useLiveData(path, fallback = []) {
  const [position, setPosition] = useState({path, page: 0})
  const page = path === position.path ? position.page : 0
  const [version, refresh] = useState(0)
  const [result, setResult] = useState({})
  const key = path + ':' + page
  const current = result.key === key ? result : {}
  const move = value => setPosition({path, page: value})
  const reload = () => refresh(v => v + 1)
  useEffect(() => {
    if (position.path !== path) move(0)
    let active = true
    let sequence = 0
    const load = async () => {
      const id = ++sequence
      try {
        const params = Array.isArray(fallback) ? {limit: 50, offset: page * 50} : {}
        const response = await api.get(path, {params})
        if (!active || sequence !== id) return
        if (page && !response.data.length) return move(page - 1)
        setResult({key, data: response.data, more: response.headers['x-has-more'] === 'true'})
      } catch (err) {
        if (active && sequence === id) setResult({key, error: errorMessage(err)})
      }
    }
    load()
    const timer = window.setInterval(load, 15000)
    window.addEventListener(refreshEvent, load)
    return () => {
      active = false
      window.clearInterval(timer)
      window.removeEventListener(refreshEvent, load)
    }
  }, [path, page, version])
  const error = current.error
  const pager = error ? <div role="alert">{error} <button className="button ghost" onClick={reload}>Retry</button></div>
    : <Pager page={page} more={current.more} move={move} label={path.split('?')[0]} />
  return {data: current.data ?? fallback, live: !!current.data, error, reload, pager}
}

function Notice({ children, error = false }) {
  if (!children) return null
  return <p className={error ? 'workflow-notice error' : 'workflow-notice'} role={error ? 'alert' : 'status'}>{children}</p>
}

function PageHeader({ eyebrow, title, description }) {
  return <div className="page-intro"><div><p className="eyebrow blue">{eyebrow}</p><h2>{title}</h2><p>{description}</p></div></div>
}

function WorkflowButton({ children, onClick, variant = '', disabled = false }) {
  return <button className={`button ${variant}`} onClick={onClick} disabled={disabled}>{children}</button>
}

export function ReconciliationPage() {
  const [filter, setFilter] = useState('all')
  const { data: rows, live, error, reload, pager } = useLiveData(endpoints.transactions + (filter === 'all' ? '' : '?status=' + filter))
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')

  const run = async () => {
    setBusy(true)
    setNotice('')
    try {
      const { data } = await api.post('/reconciliation/run')
      await reload()
      setNotice(`Reconciliation complete: ${data.matches} suggestions, ${data.anomalies} anomalies.`)
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const decide = async action => {
    if (!selected?.match_id) {
      setNotice('This transaction has no match to review. Run reconciliation first.')
      return
    }
    setBusy(true)
    try {
      await api.post(`/matches/${selected.match_id}/approval`, { action })
      setSelected(null)
      await reload()
      setNotice(`Decision recorded (${action}).`)
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const visible = rows

  return <>
    <PageHeader eyebrow="Matching workspace" title="Reconciliation center" description="Review explainable suggestions, confidence scores, and source invoices." />
    <div className="workflow-toolbar">
      <WorkflowButton onClick={run} disabled={busy || identity.role !== 'admin'}>{busy ? 'Working…' : 'Run reconciliation'}</WorkflowButton>
      <label>Filter <select value={filter} onChange={event => setFilter(event.target.value)}><option value="all">All statuses</option><option value="matched">Matched</option><option value="potential">Potential</option><option value="unmatched">Unmatched</option><option value="review">Review</option></select></label>
      <span className="live-pill">{live ? '● API connected' : '● API unavailable'}</span>
    </div>
    <Notice error={Boolean(error)}>{notice}</Notice>
    <section className="card workflow-card">
      <table><thead><tr><th>Date / ID</th><th>Transaction</th><th>Amount</th><th>Confidence</th><th>Status</th><th /></tr></thead>
        <tbody>{visible.map(row => <tr key={row.id} onClick={() => setSelected(row)}>
          <td data-label="Date / ID"><b>{row.id}</b><small>{row.transaction_date}</small></td>
          <td data-label="Transaction"><b>{row.description}</b><small>{row.invoice?.invoice_number || row.reference || 'No invoice reference'}</small></td>
          <td data-label="Amount"><b>{row.amount} {row.currency}</b></td>
          <td data-label="Confidence"><div className="confidence"><div><span style={{ width: `${row.score || 0}%` }} /></div><b>{row.score == null ? '—' : `${row.score}%`}</b></div></td>
          <td data-label="Status"><span className="badge">{row.status}</span></td><td data-label="Actions"><button className="button ghost" onClick={() => setSelected(row)}>Details</button></td>
        </tr>)}</tbody>
      </table>
      {pager}{!error && !visible.length && <div className="empty-state"><p>No transactions in this view.</p></div>}
    </section>
    {selected && <div className="drawer">
      <button className="close" aria-label="Close" onClick={() => setSelected(null)}>×</button>
      <p className="eyebrow blue">Match review · {selected.id}</p><h2>{selected.description}</h2>
      <div className="drawer-amount">{selected.amount} {selected.currency}<small>{selected.transaction_date}</small></div>
      <div className="match-box"><div><span className="score-circle">{selected.score ?? '—'}</span><div><b>{selected.invoice?.invoice_number || 'No invoice selected'}</b><small>{selected.score == null ? 'No match score' : `${selected.score}% rule-based confidence`}</small></div></div>
        <p>{selected.explanation}</p>
        {selected.rule_ids?.length > 0 && <small>Rules: {selected.rule_ids.join(', ')}</small>}
        {selected.invoice && <p>Invoice: {selected.invoice.client_name} · {selected.invoice.amount} {selected.invoice.currency}</p>}
      </div>
      {identity.role !== 'viewer' && selected.match_status === 'suggested' && <div className="drawer-actions">
        <WorkflowButton onClick={() => decide('approve')} disabled={busy}>Approve</WorkflowButton>
        <WorkflowButton onClick={() => decide('reject')} variant="danger" disabled={busy}>Reject</WorkflowButton>
        <WorkflowButton onClick={() => decide('review')} variant="ghost" disabled={busy}>Needs review</WorkflowButton>
      </div>}
    </div>}
  </>
}

export function ApprovalCenter() {
  const { data: rows, live, error, reload, pager } = useLiveData(endpoints.transactions + '?pending=true')
  const [busyId, setBusyId] = useState(null)
  const [notice, setNotice] = useState('')
  const pending = rows

  const decide = async (row, action) => {
    setBusyId(row.match_id)
    setNotice('')
    try {
      await api.post(`/matches/${row.match_id}/approval`, { action })
      await reload()
      setNotice(`Transaction ${row.id}: ${action} recorded.`)
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusyId(null)
    }
  }

  return <>
    <PageHeader eyebrow="Human review" title="Approval center" description="Approve, reject, or return suggested matches for review. Each action is audited." />
    <Notice error={Boolean(error)}>{notice}</Notice>
    {!live && <Notice error>Approval queue is unavailable until the API reconnects.</Notice>}
    <section className="card workflow-card"><table><thead><tr><th>Transaction</th><th>Suggested invoice</th><th>Confidence</th><th>Why it matched</th><th>Decision</th></tr></thead>
      <tbody>{pending.map(row => <tr key={row.match_id}>
        <td data-label="Transaction"><b>{row.description}</b><small>{row.transaction_date} · {row.amount} {row.currency}</small></td>
        <td data-label="Suggested invoice">{row.invoice?.invoice_number || 'No invoice'}<small>{row.invoice?.client_name || ''}</small></td>
        <td data-label="Confidence">{row.score ?? 0}%</td><td data-label="Why it matched">{row.explanation}</td>
        <td data-label="Decision"><div className="workflow-actions"><WorkflowButton onClick={() => decide(row, 'approve')} disabled={identity.role === 'viewer' || busyId === row.match_id}>Approve</WorkflowButton><WorkflowButton onClick={() => decide(row, 'reject')} variant="danger" disabled={identity.role === 'viewer' || busyId === row.match_id}>Reject</WorkflowButton></div></td>
      </tr>)}</tbody></table>
      {pager}{!error && !pending.length && <div className="empty-state"><p>No suggested matches are awaiting approval.</p></div>}
    </section>
  </>
}

export function InvoiceIntelligence() {
  const { data: invoices, pager: invoicesPages, error: invoiceError } = useLiveData(endpoints.invoices)
  const { data: documents, pager: documentsPages, reload } = useLiveData('/ocr/documents')
  const [file, setFile] = useState(null)
  const [current, setCurrent] = useState(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')

  const extract = async () => {
    if (!file) return
    setBusy(true)
    setNotice('')
    try {
      const body = new FormData()
      body.append('file', file)
      const { data } = await api.post('/ocr/extract', body, { timeout: 90000, headers: { 'Content-Type': 'multipart/form-data' } })
      setCurrent(data)
      setFile(null)
      await reload()
      setNotice(data.scanned_pages ? 'Scan processed. Review the extracted fields before verifying.' : 'Fields extracted. Review before verifying.')
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const verify = async () => {
    if (!current) return
    setBusy(true)
    try {
      const { data } = await api.post(`/ocr/${current.id}/verify`, { fields: current.fields, verified: true })
      setCurrent(data)
      await reload()
      setNotice('Invoice fields verified and saved.')
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return <>
    <PageHeader eyebrow="Invoice intelligence" title="Invoices & document extraction" description="Review invoices and verify extracted fields before using them in finance workflows." />
    <Notice>{notice}</Notice>
    {invoiceError && <Notice error>{invoiceError}</Notice>}
    <section className="card workflow-card">
      <h3>Extract invoice fields</h3><p>Text, PDF, PNG or JPEG. English scans are processed locally. Review each field before verification.</p>
      <div className="workflow-toolbar"><input type="file" aria-label="Invoice file" accept=".pdf,.txt,.png,.jpg,.jpeg" onChange={event => setFile(event.target.files?.[0] || null)} /><WorkflowButton onClick={extract} disabled={!file || busy || identity.role !== 'admin'}>{busy ? 'Processing…' : 'Extract'}</WorkflowButton></div>
      {current && <div className="ocr-review"><b>{current.filename || file?.name} · {current.confidence}% extraction confidence</b>
        {Object.entries(current.fields || {}).map(([key, value]) => <label key={key}>{key.replaceAll('_', ' ')}<input value={value ?? ''} onChange={event => setCurrent({ ...current, fields: { ...current.fields, [key]: event.target.value } })} /></label>)}
        <WorkflowButton onClick={verify} disabled={busy || current.verified || identity.role === 'viewer'}>Verify fields</WorkflowButton>
        {current.verified && <span className="badge verified">Verified</span>}
      </div>}
    </section>
    <section className="card workflow-card"><h3>Client invoices</h3><table><thead><tr><th>Invoice</th><th>Client</th><th>Amount</th><th>Due</th><th>Status</th></tr></thead><tbody>
      {invoices.map(invoice => <tr key={invoice.id}><td data-label="Invoice">{invoice.invoice_number}</td><td data-label="Client">{invoice.client_name}</td><td data-label="Amount">{invoice.amount} {invoice.currency}</td><td data-label="Due">{invoice.due_date}</td><td data-label="Status">{invoice.status}</td></tr>)}
    </tbody></table>{invoicesPages}{!invoices.length && <div className="empty-state"><p>No client invoices are loaded.</p></div>}</section>
    <section className="card workflow-card"><h3>Recent extraction history</h3><table><thead><tr><th>File</th><th>Extracted</th><th>Confidence</th><th>Review status</th></tr></thead><tbody>
      {documents.map(document => <tr key={document.id}><td data-label="File">{document.filename}</td><td data-label="Extracted">{document.created_at}</td><td data-label="Confidence">{document.confidence}%</td><td data-label="Review status">{document.verified ? 'Verified' : 'Needs review'}</td></tr>)}
    </tbody></table>{documentsPages}{!documents.length && <div className="empty-state"><p>No documents have been processed.</p></div>}</section>
  </>
}

export function AutomationCenter() {
  const { data: schedules, pager: schedulesPages, live, error, reload } = useLiveData(endpoints.automation)
  const [name, setName] = useState('Monthly reconciliation')
  const [frequency, setFrequency] = useState('monthly')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const create = async event => {
    event.preventDefault()
    setBusy(true)
    try {
      await api.post(endpoints.automation, { name, frequency, enabled: true })
      await reload()
      setNotice('Recurring reconciliation schedule created.')
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const update = async (schedule, changes) => {
    try {
      await api.patch(`${endpoints.automation}/${schedule.id}`, changes)
      await reload()
    } catch (err) {
      setNotice(errorMessage(err))
    }
  }

  const run = async schedule => {
    setBusy(true)
    try {
      await api.post(`${endpoints.automation}/${schedule.id}/run`)
      await reload()
      setNotice(`Schedule "${schedule.name}" completed.`)
    } catch (err) {
      setNotice(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return <>
    <PageHeader eyebrow="Recurring workflows" title="Automation center" description="Create schedules and review the last run status. Scheduled runs are executed by the backend." />
    <Notice error={Boolean(error)}>{notice}</Notice>
    <section className="card workflow-card"><h3>New schedule</h3><form className="workflow-toolbar" onSubmit={create}>
      <input aria-label="Schedule name" value={name} onChange={event => setName(event.target.value)} required />
      <select aria-label="Schedule frequency" value={frequency} onChange={event => setFrequency(event.target.value)}><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select>
      <WorkflowButton disabled={busy}>Create schedule</WorkflowButton>
    </form></section>
    <section className="card workflow-card"><h3>Schedules</h3><table><thead><tr><th>Name</th><th>Frequency</th><th>Enabled</th><th>Last run</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      {schedules.map(schedule => <tr key={schedule.id}><td data-label="Name">{schedule.name}</td><td data-label="Frequency">{schedule.frequency}</td><td data-label="Enabled"><input aria-label={`Enable ${schedule.name}`} type="checkbox" checked={schedule.enabled} onChange={event => update(schedule, { enabled: event.target.checked })} /></td><td data-label="Last run">{schedule.last_run_at || 'Not run yet'}</td><td data-label="Status">{schedule.last_status || 'Pending'}</td><td data-label="Actions"><WorkflowButton onClick={() => run(schedule)} disabled={busy}>Run now</WorkflowButton></td></tr>)}
    </tbody></table>{schedulesPages}{!schedules.length && <div className="empty-state"><p>No schedules configured.</p></div>}</section>
    {!live && <Notice error>Scheduled automation requires the backend to be running.</Notice>}
  </>
}

export function RulesAndRates() {
  const { data: rules, pager: rulesPages, error, reload } = useLiveData(endpoints.rules)
  const { data: rates, pager: ratesPages, reload: reloadRates } = useLiveData('/exchange-rates')
  const [name, setName] = useState('')
  const [type, setType] = useState('amount_tolerance')
  const [value, setValue] = useState('5')
  const [currency, setCurrency] = useState('USD')
  const [rate, setRate] = useState('')
  const [effectiveDate, setEffectiveDate] = useState(new Date().toISOString().slice(0, 10))
  const [notice, setNotice] = useState('')

  const createRule = async event => {
    event.preventDefault()
    const amount = Number(value)
    const config = type === 'amount_tolerance' ? { amount } : { days: amount }
    try {
      await api.post(endpoints.rules, { name, rule_type: type, config, enabled: true })
      await reload()
      setName('')
      setNotice('Rule created and audit logged.')
    } catch (err) {
      setNotice(errorMessage(err))
    }
  }

  const toggle = async rule => {
    try {
      await api.patch(`${endpoints.rules}/${rule.id}`, { enabled: !rule.enabled })
      await reload()
    } catch (err) {
      setNotice(errorMessage(err))
    }
  }

  const remove = async rule => {
    try {
      await api.delete(`${endpoints.rules}/${rule.id}`)
      await reload()
      setNotice('Rule deleted.')
    } catch (err) {
      setNotice(errorMessage(err))
    }
  }

  const saveRate = async event => {
    event.preventDefault()
    try {
      await api.post('/exchange-rates', { currency, rate_to_inr: rate, effective_date: effectiveDate })
      await reloadRates()
      setNotice(`${currency} exchange rate saved.`)
    } catch (err) {
      setNotice(errorMessage(err))
    }
  }

  return <>
    <PageHeader eyebrow="Reconciliation configuration" title="Rules & exchange rates" description="Configure the supported matching tolerances and dated FX rates used for cross-currency comparisons." />
    <Notice error={Boolean(error)}>{notice}</Notice>
    <section className="card workflow-card"><h3>Create a rule</h3><form className="workflow-toolbar" onSubmit={createRule}>
      <input aria-label="Rule name" value={name} onChange={event => setName(event.target.value)} placeholder="e.g. Allow small rounding differences" required />
      <select aria-label="Rule type" value={type} onChange={event => setType(event.target.value)}><option value="amount_tolerance">Amount tolerance (INR)</option><option value="date_tolerance">Date tolerance (days)</option><option value="aged_transaction">Flag old transactions (days)</option></select>
      <input aria-label="Tolerance value" type="number" min={type === 'amount_tolerance' ? '0.01' : '1'} step={type === 'amount_tolerance' ? '0.01' : '1'} value={value} onChange={event => setValue(event.target.value)} required />
      <WorkflowButton>Create rule</WorkflowButton>
    </form><p className="workflow-help">Rules are deterministic. Amount and date tolerances affect matching; age rules add review anomalies.</p></section>
    <section className="card workflow-card"><h3>Active rules</h3><table><thead><tr><th>Rule</th><th>Type</th><th>Configuration</th><th>Enabled</th><th /></tr></thead><tbody>
      {rules.map(rule => <tr key={rule.id}><td data-label="Rule">{rule.name}</td><td data-label="Type">{rule.rule_type}</td><td data-label="Configuration">{JSON.stringify(rule.config)}</td><td data-label="Enabled"><input aria-label={`Enable ${rule.name}`} type="checkbox" checked={rule.enabled} onChange={() => toggle(rule)} /></td><td data-label="Actions"><button className="button danger" onClick={() => remove(rule)}>Delete</button></td></tr>)}
    </tbody></table>{rulesPages}{!rules.length && <div className="empty-state"><p>No rules configured.</p></div>}</section>
    <section className="card workflow-card"><h3>Exchange rates to INR</h3><form className="workflow-toolbar" onSubmit={saveRate}>
      <select aria-label="Currency" value={currency} onChange={event => setCurrency(event.target.value)}><option>USD</option><option>EUR</option><option>GBP</option></select>
      <input aria-label="Rate to INR" type="number" min="0.00000001" step="0.00000001" value={rate} onChange={event => setRate(event.target.value)} placeholder="INR per unit" required />
      <input aria-label="Effective date" type="date" value={effectiveDate} onChange={event => setEffectiveDate(event.target.value)} required />
      <WorkflowButton>Save dated rate</WorkflowButton>
    </form><table><thead><tr><th>Currency</th><th>Effective date</th><th>INR rate</th></tr></thead><tbody>{rates.map(item => <tr key={item.id}><td data-label="Currency">{item.currency}</td><td data-label="Effective date">{item.effective_date}</td><td data-label="INR rate">{item.rate_to_inr}</td></tr>)}</tbody></table>
      {ratesPages}<p className="workflow-help">These rates are manually maintained. If no applicable rate exists, the matcher uses its documented fallback estimate.</p>
    </section>
  </>
}

export function RiskAnalytics() {
  const { data, live, error } = useLiveData(endpoints.risk, {})
  return <>
    <PageHeader eyebrow="Risk monitoring" title="Risk & analytics" description="Review open anomalies and rule-based risk indicators from the current ledger." />
    <Notice error={Boolean(error)}>{error}</Notice>
    <div className="kpi-grid">
      <div className="kpi red"><div className="kpi-top">High-risk anomalies</div><strong>{data.high_risk_anomalies ?? 0}</strong></div>
      <div className="kpi orange"><div className="kpi-top">Open anomalies</div><strong>{data.open_anomalies ?? 0}</strong></div>
      <div className="kpi blue"><div className="kpi-top">API status</div><strong>{live ? 'Live' : 'Offline'}</strong></div>
    </div>
    <section className="card workflow-card"><h3>Open patterns</h3><table><thead><tr><th>Anomaly type</th><th>Occurrences</th></tr></thead><tbody>{(data.patterns || []).map(pattern => <tr key={pattern.type}><td data-label="Anomaly type">{pattern.type}</td><td data-label="Occurrences">{pattern.count}</td></tr>)}</tbody></table>
      {!(data.patterns || []).length && <div className="empty-state"><p>No open risk patterns.</p></div>}
      <p className="workflow-help">These are rule-based counts, not a machine-learned forecast.</p>
    </section>
  </>
}

export function ReportsAndAudit() {
  const [failure, setFailure] = useState('')
  async function download(type) {
    setFailure('')
    try {
      const { data } = await api.get('/reports/' + type + '.csv', { responseType: 'blob' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(data)
      link.download = type + '.csv'
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 10000)
    } catch { setFailure('Report download failed. Try again.') }
  }
  const { data: logs, pager: logsPages, error } = useLiveData(endpoints.audit)
  return <>
    <PageHeader eyebrow="Evidence and exports" title="Reports & audit trail" description="Download reconciliation outputs and inspect recorded decisions." />
    <Notice error={Boolean(error)}>{error}</Notice>
    <div className="workflow-actions">
      <Notice error>{failure}</Notice>
      <WorkflowButton onClick={() => download('reconciliation')}>Download reconciliation CSV</WorkflowButton>
      <WorkflowButton variant="ghost" onClick={() => download('anomalies')}>Download anomalies CSV</WorkflowButton>
    </div>
    <section className="card workflow-card"><h3>Recent audit events</h3><table><thead><tr><th>Time</th><th>Action</th><th>Entity</th><th>Actor</th><th>Details</th></tr></thead><tbody>
      {logs.map(item => <tr key={item.id}><td data-label="Time">{item.created_at}</td><td data-label="Action">{item.action}</td><td data-label="Entity">{item.entity_type} · {item.entity_id}</td><td data-label="Actor">{item.actor}</td><td data-label="Details">{item.explanation || JSON.stringify(item.new_value || {})}</td></tr>)}
    </tbody></table>{logsPages}{!logs.length && <div className="empty-state"><p>No audit events recorded.</p></div>}</section>
  </>
}

export function RealtimeBridge() {
  useEffect(() => {
    let stopped = false
    let socket
    let retryTimer
    let retryDelay = 1000
    const apiBase = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/+$/, '')
    const socketUrl = `${apiBase.replace(/^http/, 'ws')}/ws`
    const connect = () => {
      if (stopped) return
      socket = new WebSocket(socketUrl)
      socket.onopen = () => { socket.send(socketKey()); retryDelay = 1000 }
      socket.onmessage = event => {
        let detail = event.data
        try { detail = JSON.parse(event.data) } catch { /* non-JSON notifications still invalidate data */ }
        window.dispatchEvent(new CustomEvent(refreshEvent, { detail }))
      }
      socket.onclose = event => {
        if (stopped || event.code === 1008) return
        retryTimer = window.setTimeout(connect, retryDelay)
        retryDelay = Math.min(retryDelay * 2, 30000)
      }
      socket.onerror = () => socket.close()
    }
    connect()
    return () => {
      stopped = true
      window.clearTimeout(retryTimer)
      socket?.close()
    }
  }, [])
  return null
}
