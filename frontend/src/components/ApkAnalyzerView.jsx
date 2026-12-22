import React, { useState } from 'react';
import { ShieldAlert, Smartphone, Upload } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function ApkAnalyzerView({ lang, onToast, onCompleted }) {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      onToast('Please upload an APK file.');
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api.analyzeApk(fd);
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
          <h1>Module 6 — Malicious APK Static Analyzer</h1>
          <p>
            Performs static inspection on uploaded Android APK files: parses <code>AndroidManifest.xml</code> (plain or binary AXML), scores dangerous permissions (Accessibility + SMS OTP interception, dropper, overlay), checks signing certificates, and extracts embedded URLs/IPs.
          </p>
        </div>
      </div>

      <div className="callout callout-info" style={{ marginBottom: 18 }}>
        <ShieldAlert size={17} style={{ flexShrink: 0, marginTop: 1 }} />
        <div>
          <strong>Scope Note:</strong> This module analyzes uploaded APK archives statically (without executing them). It does not scan installed apps on a device or replace dynamic sandbox malware detonation (e.g., MobSF / VirusTotal).
        </div>
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><Smartphone size={16} /> Upload APK File</div>
          <form onSubmit={handleAnalyze}>
            <label className="dropzone" style={{ marginBottom: 14 }}>
              <Upload size={24} />
              <div style={{ fontWeight: 600 }}>{file ? file.name : 'Click to upload .apk archive'}</div>
              <div style={{ fontSize: 11.5 }}>Static ZIP / Manifest / Certificate / URL inspection</div>
              <input type="file" accept=".apk,.zip" hidden onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Inspecting Archive...</> : 'Run Static APK Analysis'}
            </button>
          </form>

          <div style={{ borderTop: '1px solid var(--border)', marginTop: 16, paddingTop: 12 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Test Real Bundled Sample APKs
            </div>
            <div className="sample-bar" style={{ marginTop: 0 }}>
              <button type="button" id="sample-apk-bad-btn" className="btn btn-danger btn-sm" disabled={loading} onClick={() => runSample('apk_suspicious')}>
                Suspicious SBI KYC APK
              </button>
              <button type="button" className="btn btn-allow btn-sm" disabled={loading} onClick={() => runSample('apk_benign')}>
                Benign Timetable APK
              </button>
            </div>
          </div>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={onCompleted} />
      </div>
    </div>
  );
}
