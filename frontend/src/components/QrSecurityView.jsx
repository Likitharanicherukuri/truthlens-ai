import React, { useState } from 'react';
import { Camera, QrCode, Upload } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function QrSecurityView({ lang, onToast, onCompleted }) {
  const [file, setFile] = useState(null);
  const [payloadText, setPayloadText] = useState('');
  const [expectedMerchant, setExpectedMerchant] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleScanImage = async (e) => {
    e.preventDefault();
    if (!file && !payloadText.trim()) {
      onToast('Upload a QR code image or paste a decoded payload.');
      return;
    }
    setLoading(true);
    try {
      let res;
      if (file) {
        const fd = new FormData();
        fd.append('file', file);
        fd.append('expected_merchant', expectedMerchant);
        res = await api.analyzeQrImage(fd);
      } else {
        res = await api.analyzeQrString({ payload: payloadText.trim(), expected_merchant: expectedMerchant });
      }
      setResult(res);
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const runSample = async (key) => {
    setLoading(true);
    try {
      const res = await api.runSample(key);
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
          <h1>Module 4 — QR Code Security Inspector</h1>
          <p>
            Decodes QR images via pyzbar &amp; OpenCV, parses UPI payment-intent parameters (VPA, merchant name, amount, merchant code), catches deceptive URL redirects, and flags QR sticker-swap mismatches.
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><QrCode size={16} /> Inspect QR Code</div>
          <form onSubmit={handleScanImage}>
            <label className="dropzone" style={{ marginBottom: 10 }}>
              <Upload size={24} />
              <div style={{ fontWeight: 600 }}>{file ? file.name : 'Upload QR code image (PNG / JPG)'}</div>
              <div style={{ fontSize: 11.5 }}>Decoded locally before opening any link or payment</div>
              <input type="file" accept="image/*" hidden onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <label className="btn btn-secondary btn-sm" style={{ width: '100%', marginBottom: 14, cursor: 'pointer' }}>
              <Camera size={14} /> Take Photo / Scan QR with Mobile Camera
              <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>

            <div className="field">
              <label>Or paste raw QR payload string</label>
              <input
                className="input mono"
                value={payloadText}
                onChange={(e) => setPayloadText(e.target.value)}
                placeholder="upi://pay?pa=... or http://..."
              />
            </div>

            <div className="field">
              <label>Expected Merchant Name (optional sticker-swap check)</label>
              <input
                className="input"
                value={expectedMerchant}
                onChange={(e) => setExpectedMerchant(e.target.value)}
                placeholder="e.g., Vignan Campus Bookshop"
              />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Decoding &amp; Checking...</> : 'Verify QR Destination'}
            </button>
          </form>

          <div style={{ borderTop: '1px solid var(--border)', marginTop: 16, paddingTop: 12 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Test Real Generated QR Images
            </div>
            <div className="sample-bar" style={{ marginTop: 0 }}>
              <button type="button" id="sample-qr-scam-btn" className="btn btn-danger btn-sm" disabled={loading} onClick={() => runSample('qr_scam')}>
                Fake Refund UPI QR
              </button>
              <button type="button" className="btn btn-danger btn-sm" disabled={loading} onClick={() => runSample('qr_phishing_url')}>
                Phishing URL QR
              </button>
              <button type="button" className="btn btn-allow btn-sm" disabled={loading} onClick={() => runSample('qr_safe')}>
                Safe Merchant QR
              </button>
            </div>
          </div>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={onCompleted} />
      </div>
    </div>
  );
}
