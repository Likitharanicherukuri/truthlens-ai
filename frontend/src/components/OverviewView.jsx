import React from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  FileSearch,
  QrCode,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Wallet,
} from 'lucide-react';
import { UI_TEXT } from '../i18n';

export default function OverviewView({ stats, lang, onNavigate, onInspectRecord }) {
  const t = UI_TEXT[lang] || UI_TEXT.en;
  const dc = (stats && stats.decision_counts) || { ALLOW: 0, WARN: 0, HOLD: 0, BLOCK: 0 };
  const total = Math.max(1, (stats && stats.total_scans) || 0);
  const mm = (stats && stats.model_metrics) || {};

  const launchers = [
    { id: 'misinformation', icon: FileSearch, title: 'Multimodal Misinformation', desc: 'EN/TE/HI text ML, image ELA & reuse hash, audio/video checks & RAG citations.' },
    { id: 'prepublish', icon: ShieldCheck, title: 'Pre-Publication Gate', desc: 'Screen drafts before publishing: Allow, Warn, Hold for Review, or Block.' },
    { id: 'payment', icon: Wallet, title: 'Payment Screenshot Forensics', desc: 'Tesseract OCR field validation & ELA tampering check for UPI screenshots.' },
    { id: 'qr', icon: QrCode, title: 'QR Code Security', desc: 'Decode UPI payment intents & URLs, catch refund lures and merchant swaps.' },
    { id: 'phishing', icon: ShieldAlert, title: 'Phishing & Scam Messages', desc: 'Detect fake KYC/OTP SMS, lookalike bank domains, and punycode URLs.' },
    { id: 'apk', icon: Smartphone, title: 'APK Static Analyzer', desc: 'Inspect AndroidManifest permissions, signing certs, and embedded C2 URLs.' },
  ];

  return (
    <div className="stack" style={{ gap: 20 }}>
      <div className="page-header" style={{ marginBottom: 4 }}>
        <div>
          <h1>Unified AI Risk Assessment Dashboard</h1>
          <p>
            Single platform combining multimodal misinformation verification (English, Telugu, Hindi), digital media forensics, fraud prevention, and pre-publication moderation.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => onNavigate('prepublish')}>
          <ShieldCheck size={15} /> Submit Draft to Gate
        </button>
      </div>

      {/* KPI Row */}
      <div className="grid-4">
        <div className="stat-card">
          <div className="stat-top"><span>{t.totalScans}</span><Activity size={16} color="#0b4f6c" /></div>
          <div className="stat-value mono">{stats ? stats.total_scans : '—'}</div>
          <div className="stat-foot">Across all 6 detection modules</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{t.avgRisk}</span><AlertTriangle size={16} color="#b45309" /></div>
          <div className="stat-value mono">{stats ? `${stats.average_risk_score}` : '—'}</div>
          <div className="stat-foot">Calibrated 0–100 risk scale</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{t.pendingReview}</span><Scale size={16} color="#1d4ed8" /></div>
          <div className="stat-value mono">{stats ? stats.pending_moderation : '—'}</div>
          <div className="stat-foot">{stats ? `${stats.open_appeals} open appeal(s)` : 'Moderator queue'}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{t.ragSources}</span><BookOpen size={16} color="#047857" /></div>
          <div className="stat-value mono">{stats ? stats.rag_sources_count : '—'}</div>
          <div className="stat-foot">{stats ? `${stats.archived_media_hashes} archived media hash(es)` : 'Evidence registry'}</div>
        </div>
      </div>

      {/* Decision Distribution + Model Evaluation */}
      <div className="grid-2">
        <div className="card">
          <div className="card-title">Pre-Publication &amp; Risk Decisions</div>
          {[
            { key: 'ALLOW', label: 'ALLOW — Low Risk / Verified', color: '#047857' },
            { key: 'WARN', label: 'WARN — Caution Advised', color: '#b45309' },
            { key: 'HOLD', label: 'HOLD — Human Moderator Review', color: '#1d4ed8' },
            { key: 'BLOCK', label: 'BLOCK — High-Confidence Fraud/Fake', color: '#b91c1c' },
          ].map((d) => {
            const count = dc[d.key] || 0;
            const pct = Math.round((count / total) * 100);
            return (
              <div className="bar-row" key={d.key}>
                <div className="bar-label">
                  <span>{d.label}</span>
                  <span className="mono">{count} ({pct}%)</span>
                </div>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${pct}%`, background: d.color }} />
                </div>
              </div>
            );
          })}
        </div>

        <div className="card">
          <div className="card-title">Live Baseline Model Evaluation</div>
          <div style={{ fontSize: 12.5, color: 'var(--ink-secondary)', marginBottom: 12 }}>
            {mm.model || 'Char-Ngram TF-IDF + LogisticRegression (EN/TE/HI)'}
          </div>
          <div className="kv-grid" style={{ marginBottom: 10 }}>
            <div className="kv-item">
              <div className="kv-key">CV Accuracy ({mm.cv_folds || 5}-fold)</div>
              <div className="kv-val">{mm.accuracy ? `${(mm.accuracy * 100).toFixed(1)}%` : '—'}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Macro F1 Score</div>
              <div className="kv-val">{mm.macro_f1 ? `${(mm.macro_f1 * 100).toFixed(1)}%` : '—'}</div>
            </div>
          </div>
          <div style={{ fontSize: 11.8, color: 'var(--ink-muted)', lineHeight: 1.45 }}>
            {mm.note || 'Trained on balanced EN/TE/HI baseline corpus. Extend with Weibo/LIAR/IndicFake datasets for full benchmark publication.'}
          </div>
        </div>
      </div>

      {/* Module Launchers */}
      <div>
        <div className="card-title" style={{ marginBottom: 12 }}>Security &amp; Verification Modules</div>
        <div className="grid-3">
          {launchers.map((m) => {
            const Icon = m.icon;
            return (
              <button key={m.id} type="button" className="launcher-card" onClick={() => onNavigate(m.id)}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%' }}>
                  <div className="launcher-icon"><Icon size={18} /></div>
                  <ArrowRight size={15} color="#94a3b8" />
                </div>
                <div className="launcher-title">{m.title}</div>
                <div className="launcher-desc">{m.desc}</div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Recent Assessments */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
          <div className="card-title" style={{ marginBottom: 0 }}>Recent Assessments</div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('history')}>
            View All History <ArrowRight size={13} />
          </button>
        </div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Submission</th>
                <th>Module</th>
                <th>Score</th>
                <th>Decision</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {(stats?.recent || []).map((r) => (
                <tr key={r.id}>
                  <td style={{ fontWeight: 600, maxWidth: 340, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {r.title}
                  </td>
                  <td><span className="badge badge-muted">{r.module}</span></td>
                  <td className="mono" style={{ fontWeight: 700 }}>{Number(r.overall_risk_score).toFixed(1)}</td>
                  <td><span className={`badge badge-${r.decision}`}>{r.decision}</span></td>
                  <td>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => onInspectRecord(r)}>
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
