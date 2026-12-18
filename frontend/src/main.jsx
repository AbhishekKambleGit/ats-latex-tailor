import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {request} from './api.js';
import './style.css';

const starter = String.raw`\documentclass{article}
\begin{document}
Replace this text with your resume.
\end{document}`;
const statuses = ['Draft', 'Applied', 'Interview', 'Offer', 'Closed'];

function Tracker() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [company, setCompany] = useState('');
  const [role, setRole] = useState('');
  async function sync(action) {
    setBusy(true);
    try {
      if (action) await action();
      setRows(await request('applications'));
      setError('');
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  useEffect(() => { sync(); }, []);
  function add(e) {
    e.preventDefault();
    sync(async () => {
      await request('applications', 'POST', {company, role, status: 'Draft'});
      setCompany(''); setRole('');
    });
  }
  return <section className="card"><h2>Application tracker</h2>
    <form onSubmit={add} className="flex flex-wrap gap-2 mt-4">
      <input required maxLength="160" placeholder="Company" aria-label="Company" value={company} onChange={e=>setCompany(e.target.value)}/>
      <input required maxLength="160" placeholder="Role" aria-label="Role" value={role} onChange={e=>setRole(e.target.value)}/>
      <button disabled={busy}>Add application</button>
    </form>{error && <p role="alert">{error}</p>}
    <div className="overflow-x-auto"><table><thead><tr><th>Company</th><th>Role</th><th>Status</th><th></th></tr></thead>
    <tbody>{rows.map(r=><tr key={r.id}><td>{r.company}</td><td>{r.role}</td><td>
      <select aria-label={'Status for '+r.company} disabled={busy} value={r.status} onChange={e=>sync(()=>request('applications/'+r.id,'PUT',{company:r.company,role:r.role,status:e.target.value}))}>
      {statuses.map(s=><option key={s}>{s}</option>)}</select></td><td>
      <button disabled={busy} onClick={()=>{if(confirm('Delete this application?')) sync(()=>request('applications/'+r.id,'DELETE'));}}>Delete</button></td></tr>)}
    {!rows.length && <tr><td colSpan="4">No applications recorded.</td></tr>}</tbody></table></div>
  </section>;
}

function App() {
  const [tex,setTex]=useState(starter), [jd,setJd]=useState('');
  const [result,setResult]=useState(null), [pdf,setPdf]=useState(null);
  const [busy,setBusy]=useState(''), [error,setError]=useState('');
  useEffect(() => () => { if (pdf?.url) URL.revokeObjectURL(pdf.url); }, [pdf]);
  function reset() { setResult(null); setPdf(null); setError(''); }
  async function run(kind) {
    setBusy(kind); setError('');
    try {
      if(kind==='analyze') {
        setPdf(null);
        setResult(await request('analyze','POST',{tex,jd}));
      } else {
        const source = result?.tailored_tex ?? tex;
        setPdf({diagnostic: 'Loading LaTeX in your browser. The first download may take a minute…'});
        const {compile} = await import('./compile.js');
        setPdf(await compile(source, diagnostic => setPdf({diagnostic})));
      }
    } catch(e) {
      if (kind === 'compile') setPdf({diagnostic: e.message});
      else setError(e.message);
    }
    finally { setBusy(''); }
  }
  return <><header><span className="symbol" aria-hidden="true">T<span>/</span></span><b>ATS LaTeX Tailor</b></header>
  <main><h1>Resume workspace</h1><div className="grid gap-5 lg:grid-cols-2 items-start">
    <section className="card"><label htmlFor="tex">Master LaTeX</label>
      <textarea id="tex" className="editor" spellCheck="false" disabled={!!busy} value={tex} onChange={e=>{setTex(e.target.value);reset();}}/>
      <label htmlFor="jd">Target job description</label><textarea id="jd" placeholder="Paste the role requirements…" disabled={!!busy} value={jd} onChange={e=>{setJd(e.target.value);reset();}}/>
      <button className="primary" disabled={!!busy || !jd.trim() || !tex.trim()} onClick={()=>run('analyze')}>{busy==='analyze'?'Analyzing…':'Analyze & Tailor'}</button>
      {error && <p role="alert">{error}</p>}
    </section><div className="grid gap-5"><section className="card">
      <div className="flex items-center justify-between"><h2>ATS match</h2><strong className="score">{result?.score ?? '—'}<small> / 100</small></strong></div>
      <meter aria-label="ATS match score" min="0" max="100" value={result?.score ?? 0}/>
      {result ? <><p>Action-verb coverage: {result.action_verb_coverage}%</p><h3>Missing keywords</h3><div className="chips">{result.missing_keywords.map(k=><span key={k}>{k}</span>)}{!result.missing_keywords.length && 'All identified terms matched.'}</div>
      <details><summary>Matched keywords ({result.matched_keywords.length})</summary>{result.matched_keywords.join(', ')}</details>
      <h3>Section and bullet changes</h3>{result.moves.map(m=><p key={m.line}><b>{m.section} · Line {m.line} → {m.to_line}</b><br/>{m.text}</p>)}
      {!result.moves.length && <p>Original bullet order retained.</p>}
      {result.suggestions.map(s=><p key={s.line}><b>{s.section} · Line {s.line}</b><br/>{s.text}<br/>{s.advice}</p>)}
      <details><summary>Tailored LaTeX</summary><textarea aria-label="Tailored LaTeX" readOnly value={result.tailored_tex}/></details></> :
      <p>Analyze a resume and job description to see keyword coverage and suggested changes.</p>}
    </section><section className="card"><div className="flex justify-between items-center"><h2>PDF proof</h2><span className="badge">{pdf?.one_page?'1 page verified':pdf?.pages ? pdf.pages+' pages':'Unverified'}</span></div>
      <p role="status">{pdf?.diagnostic ?? 'Compile the current draft to verify its page count.'}</p>
      <button disabled={!!busy || !tex.trim()} onClick={()=>run('compile')}>{busy==='compile'?'Compiling…':'Compile PDF'}</button>
      {pdf?.url && <a download="resume.pdf" href={pdf.url}>Download PDF</a>}
    </section><Tracker/></div></div></main></>;
}
createRoot(document.getElementById('root')).render(<App/>);
