import React, { useEffect, useRef, useState } from 'react'
import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { identity, signOut, api, getOrFallback, endpoints, streamCopilot } from './services/api'
import { AccessKeyControl, Invitations } from './pages/Accounts'
import Imports from './pages/Imports'
import { useLiveData, ApprovalCenter, AutomationCenter, InvoiceIntelligence, RealtimeBridge, ReconciliationPage, ReportsAndAudit, RiskAnalytics, RulesAndRates } from './pages/WorkflowPages'

const nav = [{ label:'Employees', to:'/employees', icon:'♙' }, { label:'Performance', to:'/performance', icon:'▥' }, { label:'Overview', to:'/', icon:'⌂' }, { label:'Reconciliation', to:'/reconciliation', icon:'⇄' }, { label:'Data import', to:'/imports', icon:'↥' }, { label:'Invoice intelligence', to:'/invoices', icon:'▤' }, { label:'Finance copilot', to:'/copilot', icon:'✦' }, { label:'Approval center', to:'/approvals', icon:'✓' }, { label:'Risk & analytics', to:'/risk', icon:'◒' }, { label:'Rules & settings', to:'/rules', icon:'⚙' }, { label:'Automation', to:'/automation', icon:'◷' }, { label:'Reports & audit', to:'/reports', icon:'▥' }]
const titleMap = Object.fromEntries(nav.map(n => [n.to, n.label]))
function Icon({ children }) { return <span className="icon">{children}</span> }
function Results({term, kind}) {
  const {data, pager, live} = useLiveData('/' + kind + '?q=' + encodeURIComponent(term))
  return <section><h3>{kind === 'transactions' ? 'Transactions' : 'Client invoices'}</h3>
    {live && !data.length && <p>No results</p>}
    {data.map(row => <div className="result" key={row.id}>
      <b>{row.description || row.invoice_number}</b>
      <p>{row.client_name || row.reference || row.invoice?.invoice_number} · {row.amount} {row.currency} · {row.status}</p>
      <small>{row.transaction_date || row.invoice_date} · ID {row.id}</small>
    </div>)}{pager}</section>
}

function Search() {
  const [term, setTerm] = useState('')
  return <><h2>Search workspace</h2>
    <form className="workflow-toolbar" onSubmit={event => {
      event.preventDefault()
      setTerm(event.currentTarget.elements.term.value.trim())
    }}>
      <input autoFocus name="term" aria-label="Search records" placeholder="Reference, description, client or invoice" maxLength={100} required />
      <button className="button">Find</button>
    </form>
    {term && <><Results term={term} kind="transactions" /><Results term={term} kind="invoices" /></>}
  </>
}

function Notifications() {
  const summary = useLiveData('/dashboard', {})
  const alerts = useLiveData('/anomalies?open_only=true')
  return <><h2>Notifications</h2>
    {summary.pager}
    {summary.live && <div className="workflow-actions">
      <NavLink to="/approvals">{summary.data.pending_approvals} pending approvals</NavLink>
      <NavLink to="/risk">{summary.data.open_anomalies} open anomalies</NavLink>
    </div>}
    {alerts.data.map(row => <div className="result" key={row.id}>
      <b>{row.severity} · {row.anomaly_type.replaceAll('_', ' ')}</b>
      <p>{row.explanation}</p><small>{row.created_at}</small>
    </div>)}{alerts.pager}
  </>
}

function Tools() {
  const [panel, setPanel] = useState('')
  const dialog = useRef(null)
  const location = useLocation()
  useEffect(() => { dialog.current.close() }, [location])
  function open(name) {
    setPanel(name)
    dialog.current.showModal()
  }
  return <>
    <button className="tool" onClick={() => open('Search')}>Search</button>
    <button className="tool" onClick={() => open('Notifications')}>Notifications</button>
    <dialog ref={dialog} aria-label={panel} onClose={() => setPanel('')}>
      <button className="close" aria-label="Close" onClick={() => dialog.current.close()}>×</button>
      {panel === 'Search' && <Search />}
      {panel === 'Notifications' && <Notifications />}
    </dialog>
  </>
}

function Performance() {
  const {data, pager, live, reload} = useLiveData('/performance', {})
  return <section className="card workflow-card">
    <h2>API performance</h2>
    <p>Latest 500 authenticated requests for this workspace on this server process. Resets on restart. P95 is the time within which 95% of requests finished.</p>
    <button className="button ghost" onClick={reload}>Refresh metrics</button>
    {pager}
    {live && <><h3>{data.requests} requests · {data.errors} server errors</h3>
    <table><thead><tr><th>Endpoint</th><th>Requests</th><th>P95 (ms)</th></tr></thead>
      <tbody>{data.routes.map(item => <tr key={item.route}><td data-label="Endpoint">{item.route}</td><td data-label="Requests">{item.count}</td><td data-label="P95 (ms)">{item.p95_ms}</td></tr>)}</tbody></table></>}
  </section>
}

function Shell({ children }) {
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  useEffect(() => { setCollapsed(false) }, [location])
  return <div className={`app ${collapsed ? 'collapsed' : ''}`}>
    <RealtimeBridge />
    {collapsed && <button className="shade" aria-label="Close menu" onClick={() => setCollapsed(false)} />}<aside className="sidebar">
      <div className="brand"><div className="brand-mark">Z</div><div><b>Z-Reconcile</b><small>Financial reconciliation</small></div></div>
      <div className="workspace"><div className="avatar">WS</div><div><strong>Connected workspace</strong><small>Uploaded datasets</small></div><span className="chevron">⌄</span></div>
      <nav>{nav.filter(item => identity.role === 'admin' || !['/imports','/rules','/automation','/performance','/employees'].includes(item.to)).map(item => <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => isActive ? 'active' : ''}><Icon>{item.icon}</Icon><span>{item.label}</span></NavLink>)}</nav>
      <div className="sidebar-footer"><div className="health-dot" /><div><strong>Live updates with polling fallback</strong><small>Ledger data refreshes automatically</small></div></div>
    </aside>
    <main className="main">
      <header><button className="mobile-menu" aria-label="Menu" aria-expanded={collapsed} onClick={() => setCollapsed(!collapsed)}>☰</button><div><p className="eyebrow">Workspace / {titleMap[location.pathname] || 'Overview'}</p><h1>{titleMap[location.pathname] || 'Overview'}</h1></div>
        <div className="header-actions"><Tools />{identity.role === 'admin' && <AccessKeyControl />}<span className="user">{identity.name || identity.actor} · {identity.role}</span><button className="button ghost" onClick={signOut}>Sign out</button></div>
      </header>
      <div className="content">{children}</div>
    </main>
  </div>
}
function Banner({live}) { return live ? null : <div className="demo-banner"><span>●</span> No live data connection. Start the API and add files under <code>datasets/</code>.</div> }
function Card({children, className=''}) { return <section className={`card ${className}`}>{children}</section> }
function Button({children, variant='', onClick}) { return <button onClick={onClick} className={`button ${variant}`}>{children}</button> }
function Badge({children}) { const c=String(children).toLowerCase().replaceAll(' ','-'); return <span className={`badge ${c}`}>{children}</span> }
function SectionTitle({title,sub,action}) { return <div className="section-title"><div><h2>{title}</h2>{sub&&<p>{sub}</p>}</div>{action}</div> }
function Kpi({item}) { return <div className={`kpi ${item.tone}`}><div className="kpi-top"><span>{item.label}</span><span className="kpi-icon">↗</span></div><strong>{item.value}</strong><small className={item.change.startsWith('-')?'down':''}>{item.change} <em>vs last month</em></small></div> }
function MiniChart({values=[]}) { const max=Math.max(...values,1); return <div className="chart"><div className="y-labels"><span>100%</span><span>75%</span><span>50%</span><span>25%</span><span>0%</span></div><div className="bars">{values.map((v,i)=><div className="bar-wrap" key={i}><div className="bar" style={{height:`${v/max*92}%`}}><span>{v}%</span></div><small>{i+1}</small></div>)}</div>{!values.length&&<div className="empty-state"><p>No reconciliation history yet.</p></div>}</div> }
function useData(path, fallback) { const [state,setState]=useState({data:fallback,loading:true,live:false}); useEffect(()=>{let mounted=true; const load=()=>getOrFallback(path,fallback).then(r=>mounted&&setState({data:r.data,loading:false,live:r.live})); load(); const timer=setInterval(load,15000); const onUpdate=()=>load(); window.addEventListener('zreconcile:update',onUpdate); return()=>{mounted=false;clearInterval(timer);window.removeEventListener('zreconcile:update',onUpdate)}},[path]); return state }
function dashboardView(raw){const total=raw.total_transactions||0; const rate=raw.reconciliation_rate||0; return {kpis:[{label:'Total transactions',value:String(total),change:'Current data',tone:'blue'},{label:'Reconciliation rate',value:`${rate}%`,change:'Current data',tone:'green'},{label:'Matched transactions',value:String(raw.matched_transactions||0),change:'Current data',tone:'green'},{label:'Unmatched transactions',value:String(raw.unmatched_transactions||0),change:'Current data',tone:'orange'},{label:'Pending approvals',value:String(raw.pending_approvals||0),change:'Current data',tone:'purple'}],trend:raw.trend||[]}}
function Dashboard(){const [refresh,setRefresh]=useState(0); const {data,loading,live}=useData(`${endpoints.dashboard}?refresh=${refresh}`,{}); const {data:anomalyData}=useData(endpoints.anomalies+'?open_only=true&limit=5',[]); const view=dashboardView(data); return <><Banner live={live}/><div className="page-intro"><div><p className="eyebrow blue">Workspace snapshot</p><h2>{data.company||'Workspace'} <span>✦</span></h2><p>Current values from your connected financial datasets.</p></div><Button onClick={()=>setRefresh(x=>x+1)}>↻ Refresh data</Button></div>{loading?<Loading/>:<><div className="kpi-grid">{view.kpis.map((k,i)=><Kpi item={k} key={i}/>)}</div><div className="two-col"><Card><SectionTitle title="Reconciliation health" sub="Matched rate history"/><MiniChart values={view.trend}/></Card><Card><SectionTitle title="Transaction status" sub={`${view.kpis[0].value} records in current period`}/><div className="donut-wrap"><div className="donut"><div><b>{view.kpis[1].value}</b><small>matched</small></div></div><div className="legend"><span><i className="dot green"/>Matched <b>{view.kpis[2].value}</b></span><span><i className="dot orange"/>Review <b>{view.kpis[4]?.value||'0'}</b></span><span><i className="dot red"/>Unmatched <b>{view.kpis[3].value}</b></span></div></div></Card></div><div className="two-col lower"><Card><SectionTitle title="Recent activity" action={<NavLink to="/reconciliation">View all →</NavLink>}/><Activity/></Card><Card><SectionTitle title="Critical attention" sub="Items requiring your review" action={<Badge>{data.open_anomalies ?? '—'} open</Badge>}/>{anomalyData.slice(0,5).map((a,i)=><div className="attention" key={a.id||i}><div className={`severity ${a.severity}`}>!</div><div><strong>{a.anomaly_type}</strong><small>{a.explanation}</small></div><span className="amount">{a.amount}</span></div>)}{data.open_anomalies===0&&<div className="empty-state"><p>No anomalies detected.</p></div>}</Card></div></>}</>}
function Activity(){const {data}=useData(endpoints.audit+'?limit=5',[]); return <div className="activity">{data.slice(0,5).map((a,i)=><div className="activity-row" key={a.id||i}><span className="activity-icon blue">•</span><div><strong>{a.action}</strong><small>{a.entity_type} · {a.explanation||'Audit event'}</small></div><time>{a.created_at||''}</time></div>)}{!data.length&&<div className="empty-state"><p>No audit activity yet.</p></div>}</div>}
function Loading(){return <div className="loading"><div className="spinner"/>Loading workspace data…</div>}
function Copilot(){const [messages,setMessages]=useState([]); const [input,setInput]=useState(''); const [waiting,setWaiting]=useState(false); const ask=async()=>{if(!input.trim()||waiting)return; const q=input; setInput(''); setMessages(m=>[...m,{from:'user',text:q}]); setWaiting(true); const aiIndex=messages.length+1; setMessages(m=>[...m,{from:'ai',text:''}]); try { await streamCopilot(q,event=>{if(event.type==='delta') setMessages(m=>m.map((item,index)=>index===aiIndex?{...item,text:item.text+event.text}:item)); }); } catch { setMessages(m=>m.map((item,index)=>index===aiIndex?{...item,text:'The live copilot service is unavailable. Please retry when the backend is connected.'}:item)); } finally { setWaiting(false); }}; return <><div className="page-intro"><div><p className="eyebrow blue">Intelligence layer</p><h2>Finance copilot <span className="spark">✦</span></h2><p>Ask questions about your uploaded financial records.</p></div><Badge>Database grounded</Badge></div><div className="copilot-layout"><Card className="chat-card"><div className="chat-head"><div className="copilot-avatar">✦</div><div><b>Finance copilot</b><small>Live answers from your current ledger</small></div><span className="live-pill">● LIVE API</span></div><div className="messages">{messages.map((m,i)=><div className={`message ${m.from}`} key={i}><div>{m.text||'Reading current ledger data…'}</div>{m.from==='ai'&&<small>Source: current database aggregates</small>}</div>)}{!messages.length&&!waiting&&<div className="empty-state"><p>Ask a question about your uploaded data.</p></div>}</div><div className="suggestions">{['What is our total unmatched value?','Summarize this month','Show duplicate payments'].map(s=><button key={s} onClick={()=>setInput(s)}>{s}</button>)}</div><div className="chat-input"><input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&ask()} placeholder="Ask about your financial records…"/><Button onClick={ask}>Send ↑</Button></div></Card><Card><SectionTitle title="Suggested questions" sub="Try a grounded query"/><div className="question-list">{['Which vendors have recurring discrepancies?','What is our current reconciliation rate?','Identify possible duplicate payments','Show invoices pending reconciliation'].map((q,i)=><button onClick={()=>setInput(q)} key={i}><span>✦</span>{q}<b>→</b></button>)}</div><div className="ai-note"><b>Responsible AI</b><p>Copilot is advisory. Deterministic ledger values and approval decisions remain authoritative.</p></div></Card></div></>}
function NotFound(){return <Card><div className="empty-state"><span>◌</span><h2>Nothing here yet</h2><p>This view is ready for your next workflow.</p><NavLink to="/">Return to overview</NavLink></div></Card>}
export default function App() {
  return <Shell><Routes>
    <Route path="/employees" element={identity.role === "admin" ? <Invitations /> : <NotFound />} />
    <Route path="/performance" element={identity.role === "admin" ? <Performance /> : <NotFound />} />
    <Route path="/" element={<Dashboard />} />
    <Route path="/reconciliation" element={<ReconciliationPage />} />
    <Route path="/imports" element={identity.role === 'admin' ? <Imports /> : <NotFound />} />
    <Route path="/copilot" element={<Copilot />} />
    <Route path="/rules" element={identity.role === 'admin' ? <RulesAndRates /> : <NotFound />} />
    <Route path="/invoices" element={<InvoiceIntelligence />} />
    <Route path="/approvals" element={<ApprovalCenter />} />
    <Route path="/risk" element={<RiskAnalytics />} />
    <Route path="/automation" element={identity.role === 'admin' ? <AutomationCenter /> : <NotFound />} />
    <Route path="/reports" element={<ReportsAndAudit />} />
    <Route path="*" element={<NotFound />} />
  </Routes></Shell>
}
