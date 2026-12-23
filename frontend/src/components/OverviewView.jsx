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
    { id: 'misinformation', icon: FileSearch, title: 'Content Verification', desc: 'Verify news, images, audio, and video in English, Telugu, and Hindi.' },
    { id: 'prepublish', icon: ShieldCheck, title: 'Pre-Publication Gate', desc: 'Screen drafts before publishing with Allow, Warn, Hold, or Block.' },
    { id: 'payment', icon: Wallet, title: 'Payment Check', desc: 'Check PhonePe, GPay, and Paytm screenshots for edits and missing details.' },
    { id: 'qr', icon: QrCode, title: 'QR Code Security', desc: 'Preview UPI payment and link QR destinations before you scan or pay.' },
    { id: 'phishing', icon: ShieldAlert, title: 'Phishing & Scam Check', desc: 'Spot fake KYC texts, OTP lures, lottery messages, and lookalike links.' },
    { id: 'apk', icon: Smartphone, title: 'APK Safety Check', desc: 'Review Android app permissions, certificates, and embedded links safely.' },
  ];

  return (
    <div className="stack" style={{ gap: 20 }}>
      {/* Clean Hero Header */}
      <div className="hero-strip">
        <div>
          <h1>Risk Assessment Dashboard</h1>
          <div className="hero-sub">TRUTHLENS AI · Live protection across content, payments, links, and apps</div>
        </div>
        <div className="hero-actions">
          <button type="button" className="btn btn-primary" onClick={() => onNavigate('misinformation')}>
            <FileSearch size={15} /> Verify Content
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => onNavigate('qr')}>
            <QrCode size={15} /> Scan QR
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid-4">
        <div className="stat-card">
          <div className="stat-top">
            <span>{t.totalScans}</span>
            <span className="kpi-icon kpi-teal"><Activity size={15} /></span>
          </div>
          <div className="stat-value mono">{stats ? stats.total_scans : '—'}</div>
          <div className="stat-foot">All verified checks</div>
        </div>
        <div className="stat-card">
          <div className="stat-top">
            <span>{t.avgRisk}</span>
            <span className="kpi-icon kpi-amber"><AlertTriangle size={15} /></span>
          </div>
          <div className="stat-value mono">{stats ? `${stats.average_risk_score}` : '—'}</div>
          <div className="stat-foot">Out of 100</div>
        </div>
        <div className="stat-card">
          <div className="stat-top">
            <span>{t.pendingReview}</span>
            <span className="kpi-icon kpi-blue"><Scale size={15} /></span>
          </div>
          <div className="stat-value mono">{stats ? stats.pending_moderation : '—'}</div>
          <div className="stat-foot">{stats ? `${stats.open_appeals} open appeal(s)` : 'Awaiting review'}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top">
            <span>{t.ragSources}</span>
            <span className="kpi-icon kpi-green"><BookOpen size={15} /></span>
          </div>
          <div className="stat-value mono">{stats ? stats.rag_sources_count : '—'}</div>
          <div className="stat-foot">{stats ? `${stats.archived_media_hashes} archived media item(s)` : 'Trusted registry'}</div>
        </div>
      </div>

      {/* Decision Distribution + Accuracy */}
      <div className="grid-2">
        <div className="card">
          <div className="card-title">Verdict Breakdown</div>
          {[
            { key: 'ALLOW', label: 'ALLOW — Safe / Verified', color: '#047857' },
            { key: 'WARN', label: 'WARN — Caution Advised', color: '#b45309' },
            { key: 'HOLD', label: 'HOLD — Human Review', color: '#1d4ed8' },
            { key: 'BLOCK', label: 'BLOCK — High Risk', color: '#b91c1c' },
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

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div className="card-title">Detection Quality</div>
            <div className="kv-grid" style={{ marginBottom: 14 }}>
              <div className="kv-item">
                <div className="kv-key">Accuracy</div>
                <div className="kv-val" style={{ fontSize: 22, fontWeight: 700, color: 'var(--brand)' }}>
                  {mm.accuracy ? `${(mm.accuracy * 100).toFixed(1)}%` : '—'}
                </div>
              </div>
              <div className="kv-item">
                <div className="kv-key">F1 Score</div>
                <div className="kv-val" style={{ fontSize: 22, fontWeight: 700, color: 'var(--allow-ink)' }}>
                  {mm.macro_f1 ? `${(mm.macro_f1 * 100).toFixed(1)}%` : '—'}
                </div>
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="badge badge-muted">English</span>
            <span className="badge badge-muted">Telugu · తెలుగు</span>
            <span className="badge badge-muted">Hindi · हिन्दी</span>
            <span className="badge badge-ALLOW">Evidence Backed</span>
          </div>
        </div>
      </div>

      {/* Security Tools */}
      <div>
        <div className="card-title" style={{ marginBottom: 12 }}>Security Tools</div>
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
          <div className="card-title" style={{ marginBottom: 0 }}>Recent Activity</div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('history')}>
            View All <ArrowRight size={13} />
          </button>
        </div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Tool</th>
                <th>Score</th>
                <th>Verdict</th>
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
