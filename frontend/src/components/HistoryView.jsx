import React, { useEffect, useState } from 'react';
import { Download, Trash2 } from 'lucide-react';
import { api } from '../api';

export default function HistoryView({ onInspectRecord, onToast, onCompleted }) {
  const [items, setItems] = useState([]);
  const [moduleFilter, setModuleFilter] = useState('all');
  const [decisionFilter, setDecisionFilter] = useState('all');
  const [q, setQ] = useState('');

  const load = async () => {
    try {
      const data = await api.history({ module: moduleFilter, decision: decisionFilter, q });
      setItems(data);
    } catch (err) {
      onToast(`Error: ${err.message}`);
    }
  };

  useEffect(() => {
    load();
  }, [moduleFilter, decisionFilter]);

  const exportCsv = () => {
    const header = ['id', 'module', 'title', 'language', 'risk_score', 'risk_level', 'verdict', 'decision', 'created_at'];
    const rows = items.map((r) => [
      r.id, r.module, `"${String(r.title).replace(/"/g, '""')}"`, r.language,
      r.overall_risk_score, r.risk_level, r.verdict, r.decision, r.created_at,
    ].join(','));
    const blob = new Blob([[header.join(','), ...rows].join('\n')], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'truthlens_analysis_history.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteHistoryItem(id);
      onToast('Record deleted.');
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
          <h1>Analysis History</h1>
          <p>Search, filter, inspect, and export past risk assessments across all six modules.</p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={exportCsv}>
          <Download size={14} /> Export CSV
        </button>
      </div>

      <div className="card">
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 14 }}>
          <input className="input" style={{ flex: '1 1 220px' }} placeholder="Search title or summary..." value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="select" style={{ width: 170 }} value={moduleFilter} onChange={(e) => setModuleFilter(e.target.value)}>
            <option value="all">All Modules</option>
            <option value="multimodal">Multimodal</option>
            <option value="prepublish">Pre-Publication</option>
            <option value="payment">Payment</option>
            <option value="qr">QR Security</option>
            <option value="phishing">Phishing</option>
            <option value="apk">APK</option>
          </select>
          <select className="select" style={{ width: 150 }} value={decisionFilter} onChange={(e) => setDecisionFilter(e.target.value)}>
            <option value="all">All Decisions</option>
            <option value="ALLOW">ALLOW</option>
            <option value="WARN">WARN</option>
            <option value="HOLD">HOLD</option>
            <option value="BLOCK">BLOCK</option>
          </select>
          <button type="button" className="btn btn-secondary" onClick={load}>Filter</button>
        </div>

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Module</th>
                <th>Risk</th>
                <th>Decision</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id}>
                  <td className="mono">#{r.id}</td>
                  <td style={{ fontWeight: 600, maxWidth: 290, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.title}</td>
                  <td><span className="badge badge-muted">{r.module}</span></td>
                  <td className="mono" style={{ fontWeight: 700 }}>{Number(r.overall_risk_score).toFixed(1)}</td>
                  <td><span className={`badge badge-${r.decision}`}>{r.decision}</span></td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{new Date(r.created_at).toLocaleDateString()}</td>
                  <td>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => onInspectRecord(r)}>Inspect</button>
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => handleDelete(r.id)} title="Delete"><Trash2 size={14} /></button>
                    </div>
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
