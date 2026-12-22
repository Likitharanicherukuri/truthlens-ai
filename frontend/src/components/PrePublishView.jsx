import React, { useEffect, useState } from 'react';
import { CheckCircle2, ShieldCheck, Upload } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function PrePublishView({ lang, onToast, onCompleted }) {
  const [headline, setHeadline] = useState('');
  const [text, setText] = useState('');
  const [imageFile, setImageFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [feed, setFeed] = useState([]);

  const loadFeed = async () => {
    try {
      const data = await api.feed();
      setFeed(data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadFeed();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!text.trim() && !headline.trim() && !imageFile) {
      onToast('Enter a post headline, text, or attach media.');
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('headline', headline);
      fd.append('text', text);
      fd.append('prepublish', 'true');
      if (imageFile) fd.append('image', imageFile);
      const res = await api.analyzeMultimodal(fd);
      setResult(res);
      await loadFeed();
      onCompleted && onCompleted();
      if (res.published) {
        onToast(`Gate decision: ${res.decision} — Published to verified feed.`);
      } else {
        onToast(`Gate decision: ${res.decision} — Publication stopped pending verification/review.`);
      }
    } catch (err) {
      onToast(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="stack" style={{ gap: 20 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1>Module 2 — Pre-Publication Verification Gate</h1>
          <p>
            Every draft is screened BEFORE publication inside TRUTHLENS AI. The gate assigns <strong>ALLOW</strong>, <strong>WARN</strong>, <strong>HOLD</strong> (human review), or <strong>BLOCK</strong> to prevent high-confidence misinformation and manipulated media from going live.
          </p>
        </div>
      </div>

      <div className="grid-4">
        {[
          { code: 'ALLOW', text: 'Low risk & supported — publishes immediately.' },
          { code: 'WARN', text: 'Caution needed — publishes with warning label.' },
          { code: 'HOLD', text: 'Uncertain/conflicting — paused for moderator review.' },
          { code: 'BLOCK', text: 'High-confidence fake/fraud — publication prevented.' },
        ].map((g) => (
          <div className="card" style={{ padding: 14 }} key={g.code}>
            <span className={`badge badge-${g.code}`}>{g.code}</span>
            <div style={{ fontSize: 12, color: 'var(--ink-secondary)', marginTop: 6 }}>{g.text}</div>
          </div>
        ))}
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><ShieldCheck size={16} /> Compose Post Draft</div>
          <form onSubmit={handleSubmit}>
            <div className="field">
              <label>Post Headline</label>
              <input className="input" value={headline} onChange={(e) => setHeadline(e.target.value)} placeholder="Write your post title..." />
            </div>
            <div className="field">
              <label>Post Content</label>
              <textarea className="textarea" value={text} onChange={(e) => setText(e.target.value)} placeholder="Write your announcement, news update, or claim (EN / TE / HI)..." />
            </div>
            <div className="field">
              <label>Attach Media (optional)</label>
              <label className="dropzone" style={{ padding: 14 }}>
                <Upload size={18} />
                <span style={{ fontSize: 12.5 }}>{imageFile ? imageFile.name : 'Click to attach image'}</span>
                <input type="file" accept="image/*" hidden onChange={(e) => setImageFile(e.target.files?.[0] || null)} />
              </label>
            </div>
            <div className="sample-bar" style={{ marginBottom: 12 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  setHeadline('RBI Confirms Rs 500 Notes Legal Tender');
                  setText('NPCI reiterated in an advisory that users never need to enter their UPI PIN to receive money into their bank account.');
                }}
              >
                Load Safe Draft
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  setHeadline('URGENT: Rs 500 Notes Banned Tonight!');
                  setText('BREAKING SHOCKING: RBI banned all 500 rupee notes starting tonight forward this to everyone before it gets deleted!');
                }}
              >
                Load Blocked Fake Draft
              </button>
            </div>
            <button type="submit" id="prepublish-submit-btn" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Screening Draft...</> : 'Screen & Attempt to Publish'}
            </button>
          </form>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={() => { loadFeed(); onCompleted && onCompleted(); }} />
      </div>

      {/* Verified Published Feed */}
      <div className="card">
        <div className="card-title"><CheckCircle2 size={16} color="#047857" /> Verified Platform Feed ({feed.length})</div>
        <div className="grid-2">
          {feed.map((post) => (
            <div className="card-subtle" key={post.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <span className={`badge badge-${post.decision}`}>{post.decision === 'WARN' ? 'PUBLISHED WITH WARNING' : 'VERIFIED / ALLOWED'}</span>
                <span className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)' }}>Risk {post.overall_risk_score}</span>
              </div>
              <div style={{ fontWeight: 700, fontSize: 13.5, marginBottom: 4 }}>{post.title}</div>
              <div style={{ fontSize: 12.5, color: 'var(--ink-secondary)' }}>{post.input_summary}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
