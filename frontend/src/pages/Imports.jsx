import { useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { endpoints, errorMessage, uploadImport } from '../services/api'
import { useLiveData } from './WorkflowPages'
import './imports.css'

const categories = [
  ['bank_statements', 'Bank statements', 'Bank transaction records', 'M2 9 12 3l10 6H2ZM5 12v6m5-6v6m4-6v6m5-6v6M2 21h20'],
  ['client_invoices', 'Client invoices', 'Invoices issued to customers', 'M12 3H4v18h16v-7M10 14 21 3m-8 0h8v8'],
  ['vendor_invoices', 'Vendor invoices', 'Invoices received from suppliers', 'M12 3H4v18h16v-7M21 3 10 14m8 0h-8V6'],
  ['payroll', 'Payroll', 'Employee salary records', 'M16 21v-2a6 6 0 0 0-12 0v2M14 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M18 4a4 4 0 0 1 0 7m0 3q4 1 4 7'],
  ['saas_subscriptions', 'SaaS subscriptions', 'Recurring software expenses', 'M3 10a9 9 0 0 1 16-4l2 3m0-6v6h-6m6 5a9 9 0 0 1-16 4l-2-3m0 6v-6h6'],
  ['employee_expenses', 'Employee expenses', 'Employee expense records', 'M5 3h14v18l-4-2-3 2-3-2-4 2V3Zm4 5h6m-6 4h6m-6 4h3'],
]

export default function Imports() {
  const [params] = useSearchParams()
  const selected = categories.find(([id]) => id === params.get('category')) || categories[0]
  return <>
    <div className="page-intro"><div><p className="eyebrow blue">Data import</p>
      <h2>Records by category</h2><p>Browse imported records, filter results or upload a file.</p>
    </div></div>
    <div className="imports-layout">
      <nav aria-label="Import categories" className="import-categories">
        {categories.map(([id, name, , icon]) =>
          <Link key={id} to={'?category=' + id} className={'import-link' + (id === selected[0] ? ' chosen' : '')}
            aria-current={id === selected[0] ? 'page' : 'false'}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={icon}/></svg>
            {name}
          </Link>)}
      </nav>
      <Category key={selected[0]} category={selected} />
    </div>
  </>
}

function Category({category: [id, name, description]}) {
  const picker = useRef(null)
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState(null)
  const [revision, setRevision] = useState(0)
  async function choose(file) {
    if (!file || busy) return
    setBusy(true)
    setNotice(null)
    try {
      const result = await uploadImport(file, id)
      setNotice({text: file.name + ' · ' + result.records_ok + ' imported · ' + result.records_failed + ' rejected'})
      setRevision(v => v + 1)
    } catch (err) {
      setNotice({error: true, text: errorMessage(err)})
    } finally {
      setBusy(false)
    }
  }
  return <section className="import-detail" aria-label={name}>
    <div className="card">
      <h2>{name}</h2><p>{description}</p>
      <div className={'dropzone' + (drag ? ' drag' : '')}
        onDragOver={e => { e.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onDrop={e => {
          e.preventDefault()
          setDrag(false)
          if (e.dataTransfer.files.length !== 1) return setNotice({error:true, text:'Drop one file at a time.'})
          choose(e.dataTransfer.files[0])
        }}>
        <input ref={picker} hidden type="file" accept=".csv,.xlsx,.json" onChange={e => {
          choose(e.target.files[0])
          e.target.value = ''
        }} />
        <button className="button" disabled={busy} onClick={() => picker.current.click()}>{busy ? 'Importing…' : 'Choose file'}</button>
        <p>or drop a CSV, XLSX or JSON file here</p>
      </div>
      <p className="import-note">Valid rows are saved immediately to {name}.</p>
      {notice && <p className={'workflow-notice' + (notice.error ? ' error' : '')} role={notice.error ? 'alert' : 'status'}>{notice.text}</p>}
    </div>
    <Records key={'records-' + revision} id={id} name={name} />
    <History key={revision} id={id} name={name} />
  </section>
}

const layouts = {
  bank_statements: ['Description or reference', {transaction_date:'Date', description:'Description', reference:'Reference', status:'Status'}],
  client_invoices: ['Invoice number or client', {invoice_date:'Invoice date', invoice_number:'Invoice', client_name:'Client', due_date:'Due date', status:'Status'}],
  vendor_invoices: ['Invoice number or vendor', {invoice_date:'Invoice date', invoice_number:'Invoice', vendor_name:'Vendor', due_date:'Due date', status:'Status'}],
  payroll: ['Employee name', {pay_date:'Pay date', employee_name:'Employee'}],
  saas_subscriptions: ['Vendor name', {billing_date:'Billing date', vendor_name:'Vendor'}],
  employee_expenses: ['Employee or description', {expense_date:'Expense date', employee_name:'Employee', description:'Description'}]
}

function Records({id, name}) {
  const [hint, columns] = layouts[id]
  const [params, setParams] = useState('')
  const [warning, setWarning] = useState('')
  const {data, live, error, pager} = useLiveData(endpoints.imports + '/' + id + '/records?' + params)
  const apply = event => {
    event.preventDefault()
    const values = new URLSearchParams()
    for (const [key, value] of new FormData(event.currentTarget)) {
      if (value.trim()) values.set(key, value.trim())
    }
    const from = values.get('date_from'), to = values.get('date_to')
    const min = values.get('min_amount'), max = values.get('max_amount')
    if (from && to && from > to) return setWarning('Start date must be on or before end date.')
    if (min && max && Number(min) > Number(max)) return setWarning('Minimum amount exceeds maximum amount.')
    setWarning('')
    setParams(values.toString())
  }
  return <div className="card ledger">
    <h3>Imported records</h3>
    <p>Most recently added first</p>
    <form onSubmit={apply} onReset={() => { setWarning(''); setParams('') }}>
      <div className="ledger-search">
        <input type="search" name="q" aria-label={'Search ' + name} placeholder={'Search by ' + hint.toLowerCase()} maxLength={200} />
        <button className="button" type="submit">Search</button>
        <button className="button ghost" type="reset">Reset</button>
      </div>
      <details>
        <summary>Filters</summary>
        <div className="ledger-filters">
          <label>From<input type="date" name="date_from" /></label>
          <label>To<input type="date" name="date_to" /></label>
          <label>Currency<input name="currency" maxLength={3} pattern="[A-Za-z]{3}" placeholder="e.g. INR" /></label>
          <label>Min amount<input type="number" name="min_amount" step="0.01" /></label>
          <label>Max amount<input type="number" name="max_amount" step="0.01" /></label>
          {columns.status && <label>Status<select name="status">
            <option value="">All statuses</option>
            {(id === 'bank_statements' ? ['matched','unmatched','potential','review'] : ['pending','paid','overdue']).map(status =>
              <option key={status} value={status}>{status[0].toUpperCase() + status.slice(1)}</option>)}
          </select></label>}
        </div>
        <button className="button" type="submit">Apply filters</button>
      </details>
    </form>
    {warning && <p role="alert">{warning}</p>}
    {params && <p className="criteria">{Array.from(new URLSearchParams(params), ([k,v]) => (k === 'q' ? 'Search' : k.replaceAll('_',' ')) + ': ' + v).join(' · ')}</p>}
    {!live && !error && <p role="status">Loading records…</p>}
    {live && !data.length && <p role="status">{params ? 'No matching records. Try changing the filters.' : 'No records imported in ' + name + ' yet.'}</p>}
    {!!data.length && <table aria-label={name + ' records'}>
      <thead><tr>{Object.entries(columns).map(([field, label]) => <th key={field}>{label}</th>)}<th>Amount</th></tr></thead>
      <tbody>{data.map(row => <tr key={row.id}>
        {Object.entries(columns).map(([field, label]) => <td key={field} data-label={label}>
          {field === 'status' ? <span className={'badge ' + row.status}>{row.status}</span> : row[field] || '—'}
        </td>)}
        <td data-label="Amount"><b>{row.amount} {row.currency}</b></td>
      </tr>)}</tbody>
    </table>}
    {pager}
  </div>
}

function History({id, name}) {
  const { data, live, error, pager } = useLiveData(endpoints.imports + '?category=' + id)
  const files = data.filter(file => file.category === id)
  return <div className="card">
    <h3>Import history</h3>
    {!live && !error && <p role="status">Loading history…</p>}
    {live && !files.length && <p>No files imported in {name} yet.</p>}
    {!!files.length && <table>
      <thead><tr><th>File</th><th>Uploaded</th><th>Imported</th><th>Rejected</th><th>Status</th></tr></thead>
      <tbody>{files.map(file => <tr key={file.id}>
        <td data-label="File"><b>{file.filename}</b></td>
        <td data-label="Uploaded">{file.uploaded_at.replace('T', ' ').slice(0,16)} UTC</td>
        <td data-label="Imported">{file.records_ok}</td>
        <td data-label="Rejected">{file.records_failed}</td>
        <td data-label="Status"><span className={'badge ' + (file.records_failed ? 'review' : 'imported')}>{file.status.replaceAll('_',' ')}</span></td>
      </tr>)}</tbody>
    </table>}
    {pager}
  </div>
}
