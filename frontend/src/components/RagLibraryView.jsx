import React, { useEffect, useState } from 'react';
import { BookOpen, ExternalLink, Plus } from 'lucide-react';
import { api } from '../api';

export default function RagLibraryView({ onToast, onCompleted }) {
  const [sources, setSources] = useState([]);
  const [hashes, setHashes] = useState([]);
  const [q, setQ] = useState('');
  const [language, setLanguage] = useState('all');
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    title: '', publisher: '', url: '', language: 'en',
    stance: 'contradicts', credibility_score: 0.9, published_date: '2026-12-22',
    summary: '', claim_keywords: '',
  });

  const load = async () => {
    try {
      const [s, h] = await Promise.all([api.ragSources({ q, language }), api.mediaHashes()]);
      setSources(s);
      setHashes(h);
    } catch (err) {
      onToast(`Error: ${err.message}`);
    }
  };

  useEffect(() => {
    load();
  }, [language]);

  const handleAdd = async (e) => {
    e.preventDefault();
    try {
      await api.addRagSource({ ...form, credibility_score: Number(form.credibility_score) });
      onToast('Trusted evidence source added to RAG registry.');
      setShowAdd(false);
      setForm({
        title: '', publisher: '', url: '', language: 'en',
        stance: 'contradicts', credibility_score: 0.9, published_date: '2026-12-22',
        summary: '', claim_keywords: '',
      });
      await load();
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    }
  };

  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1>RAG Trusted Evidence Knowledge Base</h1>
          <p>Curated fact-check records (PIB Fact Check, RBI, NPCI, IMD, CERT-In, AltNews, Factly, WHO, BOOM Live) and archived media perceptual hashes powering explainable verification.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setShowAdd(!showAdd)}>
          <Plus size={15} /> Add Trusted Source
        </button>
      </div>

      {showAdd && (
        <form className="card" onSubmit={handleAdd}>
          <div className="card-title">Add New Evidence Record</div>
          <div className="grid-2">
            <div className="field"><label>Title</label><input className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></div>
            <div className="field"><label>Publisher</label><input className="input" value={form.publisher} onChange={(e) => setForm({ ...form, publisher: e.target.value })} required /></div>
            <div className="field"><label>Source URL</label><input className="input" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} required /></div>
            <div className="field"><label>Published Date</label><input className="input" type="date" value={form.published_date} onChange={(e) => setForm({ ...form, published_date: e.target.value })} required /></div>
            <div className="field">
              <label>Language</label>
              <select className="select" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })}>
                <option value="en">English</option>
                <option value="te">Telugu</option>
                <option value="hi">Hindi</option>
              </select>
            </div>
            <div className="field">
              <label>Stance</label>
              <select className="select" value={form.stance} onChange={(e) => setForm({ ...form, stance: e.target.value })}>
                <option value="contradicts">Contradicts fake claim</option>
                <option value="supports">Supports real claim</option>
                <option value="official_guidance">Official safety guidance</option>
                <option value="neutral">Neutral context</option>
              </select>
            </div>
          </div>
          <div className="field"><label>Summary</label><textarea className="textarea" style={{ minHeight: 72 }} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} required /></div>
          <div className="field"><label>Claim Keywords (space/comma separated, EN/TE/HI)</label><input className="input" value={form.claim_keywords} onChange={(e) => setForm({ ...form, claim_keywords: e.target.value })} required /></div>
          <div style={{ display: 'flex', gap: 8 }}>
            <button type="submit" className="btn btn-primary">Save to Knowledge Base</button>
            <button type="button" className="btn btn-ghost" onClick={() => setShowAdd(false)}>Cancel</button>
          </div>
        </form>
      )}

      <div className="card">
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 14 }}>
          <input className="input" style={{ flex: '1 1 260px' }} placeholder="Search sources by claim, keyword, or publisher..." value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="select" style={{ width: 160 }} value={language} onChange={(e) => setLanguage(e.target.value)}>
            <option value="all">All Languages</option>
            <option value="en">English</option>
            <option value="te">Telugu</option>
            <option value="hi">Hindi</option>
          </select>
          <button type="button" className="btn btn-secondary" onClick={load}>Search</button>
        </div>

        <div className="grid-2">
          {sources.map((s) => (
            <div className="card-subtle" key={s.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <span className={`badge badge-${s.stance}`}>{s.stance.replace(/_/g, ' ')}</span>
                <span className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)' }}>
                  {s.language.toUpperCase()} · {s.published_date} · {Math.round(s.credibility_score * 100)}%
                </span>
              </div>
              <div style={{ fontWeight: 700, fontSize: 13.5, marginBottom: 4 }}>{s.title}</div>
              <div style={{ fontSize: 12.2, color: 'var(--ink-secondary)', marginBottom: 6 }}>{s.summary}</div>
              <a href={s.url} target="_blank" rel="noreferrer" style={{ fontSize: 11.8, display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                <BookOpen size={12} /> {s.publisher} <ExternalLink size={11} />
              </a>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Archived Media Perceptual Hash Registry ({hashes.length})</div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Archived Media</th>
                <th>Event Date</th>
                <th>pHash</th>
                <th>dHash</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {hashes.map((m) => (
                <tr key={m.id}>
                  <td style={{ fontWeight: 600 }}>{m.title}</td>
                  <td className="mono">{m.event_date}</td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{m.phash}</td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{m.dhash}</td>
                  <td style={{ fontSize: 12, color: 'var(--ink-secondary)' }}>{m.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
