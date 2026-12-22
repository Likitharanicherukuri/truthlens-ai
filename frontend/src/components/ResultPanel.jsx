import React, { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  Flag,
  Info,
  Share2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import { api } from '../api';

function scoreColor(score) {
  if (score >= 76) return '#b91c1c';
  if (score >= 56) return '#c2410c';
  if (score >= 32) return '#b45309';
  return '#047857';
}

function prettyScoreKey(key) {
  const map = {
    text_ml: 'Multilingual Text ML',
    sentiment_manipulation: 'Sentiment Manipulation',
    rag_evidence: 'RAG Evidence Check',
    image_forensics: 'Image Forensics (ELA/Hash)',
    audio_forensics: 'Audio Forensics',
    video_forensics: 'Video Temporal Forensics',
    url_security: 'URL Security',
    scam_message: 'Scam Message Heuristics',
    payment_validation: 'Payment Field Validation',
    ela_tampering: 'ELA Tampering Score',
    qr_security: 'QR Payload Security',
    apk_static: 'APK Static Analysis',
  };
  return map[key] || key.replace(/_/g, ' ');
}

export default function ResultPanel({ result, lang = 'en', onToast, onUpdated }) {
  const [appealOpen, setAppealOpen] = useState(false);
  const [appealReason, setAppealReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (!result) {
    return (
      <div className="card empty-state">
        <ShieldCheck size={38} strokeWidth={1.5} color="#94a3b8" />
        <div style={{ fontWeight: 700, color: '#334155', fontSize: 14.5 }}>
          Ready for Unified Risk Assessment
        </div>
        <div style={{ fontSize: 12.5, maxWidth: 340 }}>
          Submit content on the left or run one of the bundled real sample artifacts to generate calibrated scores, evidence citations, and a moderation decision.
        </div>
      </div>
    );
  }

  const score = Number(result.overall_risk_score || 0);
  const stroke = scoreColor(score);
  const r = 36;
  const circ = 2 * Math.PI * r;
  const dash = circ - (Math.min(100, Math.max(0, score)) / 100) * circ;
  const explanationText =
    (result.explanation && (result.explanation[lang] || result.explanation.en)) || '';
  const confPct = Math.round((result.confidence || 0) * 100);
  const uncPct = Math.round((result.uncertainty || 0) * 100);

  const handleAppeal = async (e) => {
    e.preventDefault();
    if (!appealReason.trim()) return;
    setSubmitting(true);
    try {
      await api.createAppeal({ analysis_id: result.id, reason: appealReason.trim() });
      onToast && onToast('Appeal submitted for human moderator review.');
      setAppealOpen(false);
      setAppealReason('');
      onUpdated && onUpdated();
    } catch (err) {
      onToast && onToast(`Error: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="card" id="result-panel">
      {/* Gauge + Decision Header */}
      <div className="gauge-box">
        <div className="gauge-ring">
          <svg width="88" height="88" viewBox="0 0 88 88" aria-label={`Risk score ${score} out of 100`}>
            <circle cx="44" cy="44" r={r} fill="none" stroke="#e2e8f0" strokeWidth="8" />
            <circle
              cx="44"
              cy="44"
              r={r}
              fill="none"
              stroke={stroke}
              strokeWidth="8"
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={dash}
              transform="rotate(-90 44 44)"
              style={{ transition: 'stroke-dashoffset 0.5s ease' }}
            />
          </svg>
          <div className="gauge-center">
            <div className="gauge-num" style={{ color: stroke }}>{score.toFixed(0)}</div>
            <div className="gauge-denom">/ 100</div>
          </div>
        </div>

        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 6 }}>
            <span className={`badge badge-${result.decision}`}>{result.decision}</span>
            <span className={`badge badge-${result.risk_level}`}>{result.risk_level} RISK</span>
            <span className="badge badge-muted">{String(result.verdict || '').replace(/_/g, ' ')}</span>
          </div>
          <h3 style={{ fontSize: 15.5, lineHeight: 1.3, marginBottom: 4 }}>{result.title}</h3>
          <div style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
            Confidence <strong className="mono">{confPct}%</strong> · Uncertainty{' '}
            <strong className="mono">{uncPct}%</strong> · Lang{' '}
            <strong className="mono">{String(result.language || 'en').toUpperCase()}</strong>
          </div>
          {result.id && (
            <div style={{ marginTop: 8 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={async () => {
                  const shareUrl = `${window.location.origin}/?report=${result.id}`;
                  const summary = `TRUTHLENS AI Verdict: ${result.decision} (Risk ${score.toFixed(0)}/100) — ${result.title}`;
                  if (navigator.share) {
                    try {
                      await navigator.share({ title: 'TRUTHLENS AI Report', text: summary, url: shareUrl });
                      return;
                    } catch {
                      // user canceled or unsupported, fall through to copy
                    }
                  }
                  try {
                    await navigator.clipboard.writeText(`${summary}\n${shareUrl}`);
                    onToast && onToast('Report link copied — ready to share!');
                  } catch {
                    onToast && onToast(shareUrl);
                  }
                }}
              >
                <Share2 size={13} /> Share Report Link
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Multilingual Explanation */}
      {explanationText && (
        <div
          className={`callout ${
            result.decision === 'BLOCK'
              ? 'callout-block'
              : result.decision === 'HOLD'
              ? 'callout-info'
              : result.decision === 'WARN'
              ? 'callout-warn'
              : 'callout-allow'
          }`}
          style={{ marginBottom: 14 }}
        >
          {result.decision === 'ALLOW' ? (
            <CheckCircle2 size={17} style={{ flexShrink: 0, marginTop: 2 }} />
          ) : result.decision === 'HOLD' ? (
            <Info size={17} style={{ flexShrink: 0, marginTop: 2 }} />
          ) : (
            <AlertTriangle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
          )}
          <div>{explanationText}</div>
        </div>
      )}

      {/* High Uncertainty Notice */}
      {uncPct >= 45 && (
        <div className="callout callout-info" style={{ marginBottom: 14 }}>
          <Info size={16} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Uncertainty-Aware Safeguard (FSDUF-inspired):</strong> Model uncertainty is elevated ({uncPct}%). Missing or conflicting evidence should be reviewed by a human moderator rather than auto-blocked.
          </div>
        </div>
      )}

      {/* Calibrated Module Scores */}
      {result.module_scores && Object.keys(result.module_scores).length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>Calibrated Module Risk Scores</div>
          {Object.entries(result.module_scores).map(([k, v]) => {
            const val = Number(v || 0);
            return (
              <div className="bar-row" key={k}>
                <div className="bar-label">
                  <span>{prettyScoreKey(k)}</span>
                  <span className="mono">{val.toFixed(1)} / 100</span>
                </div>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${Math.min(100, val)}%`, background: scoreColor(val) }} />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Findings */}
      {result.findings && result.findings.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>Forensic Findings &amp; Indicators</div>
          {result.findings.slice(0, 8).map((f, idx) => (
            <div className="finding-item" key={idx}>
              <span
                className="finding-dot"
                style={{
                  background:
                    f.severity === 'high' || f.severity === 'critical'
                      ? '#b91c1c'
                      : f.severity === 'medium'
                      ? '#b45309'
                      : '#0b4f6c',
                }}
              />
              <div>
                <div style={{ fontWeight: 600, fontSize: 12.8 }}>{f.label}</div>
                <div style={{ fontSize: 12, color: 'var(--ink-secondary)' }}>{f.detail}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Extracted Payment Fields */}
      {result.raw_details && result.raw_details.extracted_fields && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>
            Extracted Payment Details ({result.raw_details.detected_app})
          </div>
          <div className="kv-grid">
            <div className="kv-item"><div className="kv-key">Amount</div><div className="kv-val">{result.raw_details.extracted_fields.amount}</div></div>
            <div className="kv-item"><div className="kv-key">UTR / Ref ID</div><div className="kv-val">{result.raw_details.extracted_fields.reference_id}</div></div>
            <div className="kv-item"><div className="kv-key">Date</div><div className="kv-val">{result.raw_details.extracted_fields.date}</div></div>
            <div className="kv-item"><div className="kv-key">Status Text</div><div className="kv-val">{result.raw_details.extracted_fields.status}</div></div>
          </div>
        </div>
      )}

      {/* QR Parsed Fields */}
      {result.raw_details && result.raw_details.parsed && Object.keys(result.raw_details.parsed).length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>
            Decoded QR Payload ({String(result.raw_details.payload_type || '').toUpperCase()})
          </div>
          <div className="kv-grid">
            {Object.entries(result.raw_details.parsed).map(([k, v]) => (
              <div className="kv-item" key={k}>
                <div className="kv-key">{k.replace(/_/g, ' ')}</div>
                <div className="kv-val">{String(v)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* APK Permissions Table */}
      {result.raw_details && Array.isArray(result.raw_details.permissions) && result.raw_details.permissions.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>
            APK Permissions Matrix ({result.raw_details.permissions.length})
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Permission</th>
                  <th>Severity</th>
                  <th>Risk Rationale</th>
                </tr>
              </thead>
              <tbody>
                {result.raw_details.permissions.map((p) => (
                  <tr key={p.permission}>
                    <td className="mono" style={{ fontSize: 11.5 }}>{p.short_name}</td>
                    <td><span className={`badge badge-${p.severity === 'critical' ? 'CRITICAL' : p.severity === 'high' ? 'HIGH' : p.severity === 'medium' ? 'WARN' : 'muted'}`}>{p.severity}</span></td>
                    <td style={{ fontSize: 12, color: 'var(--ink-secondary)' }}>{p.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Artifacts (ELA Heatmap & Video Keyframes) */}
      {result.artifacts && result.artifacts.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>Forensic Visual Artifacts (ELA Heatmap / Keyframes)</div>
          <div className="artifact-grid">
            {result.artifacts.map((url, idx) => (
              <a key={idx} href={url} target="_blank" rel="noreferrer">
                <img src={url} alt={`Forensic artifact ${idx + 1}`} className="artifact-thumb" />
              </a>
            ))}
          </div>
        </div>
      )}

      {/* RAG Evidence Citations */}
      {result.evidence && result.evidence.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}>RAG Evidence Citations</div>
          <div className="stack" style={{ gap: 8 }}>
            {result.evidence.map((ev, idx) => (
              <div className="card-subtle" key={idx}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                  <span className={`badge badge-${ev.stance}`}>{ev.stance.replace(/_/g, ' ')}</span>
                  <span className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)' }}>
                    {ev.published_date} · Cred {Math.round(ev.credibility_score * 100)}%
                  </span>
                </div>
                <div style={{ fontWeight: 700, fontSize: 13 }}>{ev.title}</div>
                <div style={{ fontSize: 12, color: 'var(--ink-secondary)', marginTop: 3 }}>{ev.summary}</div>
                <div style={{ marginTop: 5, fontSize: 11.5 }}>
                  <a href={ev.url} target="_blank" rel="noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                    {ev.publisher} <ExternalLink size={11} />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Evidence Timeline */}
      {result.timeline && result.timeline.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 8 }}><Clock size={15} /> Evidence Timeline</div>
          <div className="timeline">
            {result.timeline.map((item, idx) => (
              <div className="timeline-item" key={idx}>
                <span
                  className="timeline-dot"
                  style={{
                    background:
                      item.type === 'alert' || item.type === 'evidence_contradict'
                        ? '#b91c1c'
                        : item.type === 'evidence_support'
                        ? '#047857'
                        : '#0b4f6c',
                  }}
                />
                <div style={{ fontSize: 11.5, fontFamily: 'var(--font-mono)', color: 'var(--ink-muted)' }}>{item.date}</div>
                <div style={{ fontSize: 12.8, fontWeight: 600 }}>{item.label}</div>
                <div style={{ fontSize: 12, color: 'var(--ink-secondary)' }}>{item.detail}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Safeguard Notices */}
      {result.safeguards && result.safeguards.length > 0 && (
        <div className="callout callout-warn" style={{ marginBottom: 14 }}>
          <ShieldAlert size={16} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            {result.safeguards.map((s, i) => (
              <div key={i} style={{ marginBottom: i < result.safeguards.length - 1 ? 4 : 0 }}>{s}</div>
            ))}
          </div>
        </div>
      )}

      {/* Appeal Action */}
      {['HOLD', 'BLOCK', 'WARN'].includes(result.decision) && result.id && (
        <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12 }}>
          {!appealOpen ? (
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setAppealOpen(true)}>
              <Flag size={13} /> Disagree with this verdict? Request Human Review
            </button>
          ) : (
            <form onSubmit={handleAppeal} className="stack" style={{ gap: 8 }}>
              <textarea
                className="textarea"
                style={{ minHeight: 72 }}
                placeholder="Explain why this content should be reconsidered by a moderator..."
                value={appealReason}
                onChange={(e) => setAppealReason(e.target.value)}
                required
              />
              <div style={{ display: 'flex', gap: 8 }}>
                <button type="submit" className="btn btn-primary btn-sm" disabled={submitting}>
                  {submitting ? 'Submitting...' : 'Submit Appeal'}
                </button>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setAppealOpen(false)}>
                  Cancel
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
