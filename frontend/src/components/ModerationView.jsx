import React, { useEffect, useState } from 'react';
import { Lock, Scale } from 'lucide-react';
import { api } from '../api';

export default function ModerationView({ user, onOpenAuth, onToast, onCompleted }) {
  const [subTab, setSubTab] = useState('queue');
  const [queue, setQueue] = useState([]);
  const [appeals, setAppeals] = useState([]);
  const [logs, setLogs] = useState([]);
  const [notes, setNotes] = useState({});
  const isMod = user && user.role === 'moderator';

  const loadAll = async () => {
    try {
      const [q, a, l] = await Promise.all([api.modQueue(), api.appeals(), api.modLogs()]);
      setQueue(q);
      setAppeals(a);
      setLogs(l);
    } catch (err) {
      onToast(`Error loading moderation data: ${err.message}`);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleDecision = async (id, decision) => {
    if (!isMod) {
      onToast('Sign in as Moderator to override decisions.');
      onOpenAuth();
      return;
    }
    const note = (notes[id] || `Moderator reviewed and set decision to ${decision}.`).trim();
    try {
      await api.overrideDecision(id, { decision, note });
      onToast(`Record #${id} updated to ${decision}.`);
      await loadAll();
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    }
  };

  const handleResolveAppeal = async (appealId, status, newDecision) => {
    if (!isMod) {
      onToast('Sign in as Moderator to resolve appeals.');
      onOpenAuth();
      return;
    }
    const note = (notes[`a_${appealId}`] || `Appeal ${status} after human evidence review.`).trim();
    try {
      await api.resolveAppeal(appealId, { status, new_decision: newDecision, resolution_note: note });
      onToast(`Appeal #${appealId} marked ${status}.`);
      await loadAll();
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    }
  };

  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1>Moderation Queue, Appeals &amp; Audit Logs</h1>
          <p>Human-in-the-loop governance prevents false positives from automated blocking. Moderators inspect evidence, override decisions, and resolve user appeals with a full audit trail.</p>
        </div>
        {!isMod && (
          <button type="button" className="btn btn-primary" onClick={onOpenAuth}>
            <Lock size={14} /> Sign In as Moderator
          </button>
        )}
      </div>

      {!isMod && (
        <div className="callout callout-info">
          <Scale size={16} style={{ flexShrink: 0, marginTop: 1 }} />
          <div>
            Viewing in read-only mode. Click <strong>Sign In as Moderator</strong> (or use Demo Moderator in the auth modal) to approve, warn, hold, block, or resolve appeals.
          </div>
        </div>
      )}

      <div className="tabs">
        <button type="button" className={`tab-btn ${subTab === 'queue' ? 'active' : ''}`} onClick={() => setSubTab('queue')}>
          Review Queue ({queue.length})
        </button>
        <button type="button" className={`tab-btn ${subTab === 'appeals' ? 'active' : ''}`} onClick={() => setSubTab('appeals')}>
          User Appeals ({appeals.filter((a) => a.status === 'open').length} open)
        </button>
        <button type="button" className={`tab-btn ${subTab === 'logs' ? 'active' : ''}`} onClick={() => setSubTab('logs')}>
          Audit Log ({logs.length})
        </button>
      </div>

      {subTab === 'queue' && (
        <div className="stack" style={{ gap: 12 }}>
          {queue.map((item) => (
            <div className="card" key={item.id}>
              <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 10, marginBottom: 8 }}>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                  <span className={`badge badge-${item.decision}`}>{item.decision}</span>
                  <span className="badge badge-muted">{item.module}</span>
                  <span className={`badge badge-${item.moderation_status}`}>{item.moderation_status.replace(/_/g, ' ')}</span>
                  <span className="mono" style={{ fontSize: 12, fontWeight: 700 }}>Risk {item.overall_risk_score}</span>
                </div>
                <span className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)' }}>ID #{item.id}</span>
              </div>
              <div style={{ fontWeight: 700, fontSize: 14.5, marginBottom: 4 }}>{item.title}</div>
              <div style={{ fontSize: 12.5, color: 'var(--ink-secondary)', marginBottom: 10 }}>{item.input_summary}</div>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <input
                  className="input"
                  style={{ flex: '1 1 240px', padding: '7px 10px', fontSize: 12.5 }}
                  placeholder="Moderator review note..."
                  value={notes[item.id] || ''}
                  onChange={(e) => setNotes({ ...notes, [item.id]: e.target.value })}
                />
                <button type="button" className="btn btn-allow btn-sm" onClick={() => handleDecision(item.id, 'ALLOW')}>Allow</button>
                <button type="button" className="btn btn-warn btn-sm" onClick={() => handleDecision(item.id, 'WARN')}>Warn</button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleDecision(item.id, 'HOLD')}>Hold</button>
                <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDecision(item.id, 'BLOCK')}>Block</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {subTab === 'appeals' && (
        <div className="stack" style={{ gap: 12 }}>
          {appeals.map((a) => (
            <div className="card" key={a.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                  <span className={`badge badge-${a.status}`}>{a.status}</span>
                  <span className="badge badge-muted">Current: {a.current_decision}</span>
                </div>
                <span className="mono" style={{ fontSize: 11, color: 'var(--ink-muted)' }}>Appeal #{a.id} · Record #{a.analysis_id}</span>
              </div>
              <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 3 }}>{a.analysis_title}</div>
              <div style={{ fontSize: 12.5, color: 'var(--ink-secondary)', marginBottom: 8 }}>
                <strong>{a.appellant_name}:</strong> {a.reason}
              </div>
              {a.status === 'open' ? (
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <input
                    className="input"
                    style={{ flex: '1 1 220px', padding: '7px 10px', fontSize: 12.5 }}
                    placeholder="Resolution note..."
                    value={notes[`a_${a.id}`] || ''}
                    onChange={(e) => setNotes({ ...notes, [`a_${a.id}`]: e.target.value })}
                  />
                  <button type="button" className="btn btn-allow btn-sm" onClick={() => handleResolveAppeal(a.id, 'approved', 'WARN')}>
                    Approve (Publish w/ Caution)
                  </button>
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => handleResolveAppeal(a.id, 'rejected', 'BLOCK')}>
                    Reject Appeal
                  </button>
                </div>
              ) : (
                <div style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
                  Resolved by <strong>{a.resolved_by}</strong>: {a.resolution_note}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {subTab === 'logs' && (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Record</th>
                  <th>Actor</th>
                  <th>Transition</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="mono" style={{ fontSize: 11.5 }}>{new Date(l.created_at).toLocaleString()}</td>
                    <td className="mono">#{l.analysis_id}</td>
                    <td>{l.actor_name}</td>
                    <td>
                      {l.previous_decision ? `${l.previous_decision} → ` : ''}
                      <span className={`badge badge-${l.new_decision}`}>{l.new_decision}</span>
                    </td>
                    <td style={{ fontSize: 12.5, color: 'var(--ink-secondary)' }}>{l.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
