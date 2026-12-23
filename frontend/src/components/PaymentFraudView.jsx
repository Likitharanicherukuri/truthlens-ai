import React, { useState } from 'react';
import { Camera, ShieldAlert, Upload, Wallet } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function PaymentFraudView({ lang, onToast, onCompleted }) {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      onToast('Please select a payment screenshot image.');
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api.analyzePayment(fd);
      setResult(res);
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const runSample = async () => {
    setLoading(true);
    try {
      const res = await api.runSample('payment_suspicious');
      setResult(res);
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Payment Check</h1>
          <p>
            Check PhonePe, Google Pay, or Paytm screenshots for missing details and signs of editing.
          </p>
        </div>
      </div>

      <div className="callout callout-warn" style={{ marginBottom: 18 }}>
        <ShieldAlert size={18} style={{ flexShrink: 0, marginTop: 1 }} />
        <div>
          <strong>Important:</strong> Screenshot checks only flag signs of editing or inconsistency. They <strong>cannot confirm that money was credited</strong> — always verify inside your bank app or merchant statement.
        </div>
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><Wallet size={16} /> Upload Payment Screenshot</div>
          <form onSubmit={handleAnalyze}>
            <label className="dropzone" style={{ marginBottom: 10 }}>
              <Upload size={26} />
              <div style={{ fontWeight: 600 }}>{file ? file.name : 'Click to upload GPay / PhonePe / Paytm screenshot'}</div>
              <div style={{ fontSize: 11.5 }}>JPG or PNG • Instant receipt &amp; tamper check</div>
              <input type="file" accept="image/*" hidden onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <label className="btn btn-secondary btn-sm" style={{ width: '100%', marginBottom: 14, cursor: 'pointer' }}>
              <Camera size={14} /> Capture Receipt Photo (Mobile Camera)
              <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Running OCR &amp; ELA...</> : 'Analyze Payment Screenshot'}
            </button>
          </form>

          <div style={{ borderTop: '1px solid var(--border)', marginTop: 16, paddingTop: 12 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Try Sample Screenshot
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button type="button" id="sample-payment-btn" className="btn btn-secondary btn-sm" disabled={loading} onClick={runSample}>
                Run Tampered PhonePe Sample
              </button>
              <a className="btn btn-ghost btn-sm" href="/api/samples/sample_payment_suspicious.jpg" download>
                Download Sample JPG
              </a>
            </div>
          </div>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={onCompleted} />
      </div>
    </div>
  );
}
