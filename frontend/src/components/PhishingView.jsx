import React, { useState } from 'react';
import { ShieldAlert } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function PhishingView({ lang, onToast, onCompleted }) {
  const [url, setUrl] = useState('');
  const [messageText, setMessageText] = useState('');
  const [channel, setChannel] = useState('sms');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const presets = [
    {
      label: 'SBI KYC SMS Scam',
      url: 'http://sbi-kyc-verify-account.xyz/login?pan=update',
      channel: 'sms',
      msg: 'URGENT: Your SBI bank account KYC expired today! Account will be blocked within 2 hours. Share OTP at http://sbi-kyc-verify-account.xyz/login',
    },
    {
      label: 'Telugu Lottery Scam',
      url: 'http://bit.ly/free-prize-25l',
      channel: 'whatsapp',
      msg: 'కంగ్రాట్స్! మీరు లాటరీలో 25 లక్షలు గెలుచుకున్నారు. బహుమతి పొందడానికి వెంటనే ఓటీపీ పంపండి http://bit.ly/free-prize-25l',
    },
    {
      label: 'Hindi Electricity Bill',
      url: 'http://198.51.100.12/bill-pay',
      channel: 'sms',
      msg: 'आपका बिजली बिल बकाया है आज रात बिजली कट जाएगी तुरंत क्लिक करें http://198.51.100.12/bill-pay',
    },
    {
      label: 'Safe Official RBI Link',
      url: 'https://www.rbi.org.in',
      channel: 'email',
      msg: 'NPCI and RBI remind users never to disclose their UPI PIN or OTP to anyone.',
    },
  ];

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!url.trim() && !messageText.trim()) {
      onToast('Enter a suspicious URL or message text.');
      return;
    }
    setLoading(true);
    try {
      const res = await api.analyzePhishing({ url, message_text: messageText, channel });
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
          <h1>Module 5 — Phishing URL &amp; Scam Message Detector</h1>
          <p>
            Analyzes suspicious links, SMS, and WhatsApp forwards in English, Telugu, and Hindi for brand impersonation, typosquatting, punycode homoglyphs, IP hosts, fake KYC/OTP lures, and electricity/lottery scams.
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><ShieldAlert size={16} /> Check URL or Message</div>

          <div style={{ marginBottom: 14 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Example Scenarios
            </div>
            <div className="sample-bar" style={{ marginTop: 0 }}>
              {presets.map((p) => (
                <button
                  key={p.label}
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => { setUrl(p.url); setMessageText(p.msg); setChannel(p.channel); }}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleAnalyze}>
            <div className="field">
              <label>Suspicious URL (optional if embedded in message)</label>
              <input className="input mono" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="http://example-verify-kyc.xyz/login" />
            </div>
            <div className="field">
              <label>Channel</label>
              <select className="select" value={channel} onChange={(e) => setChannel(e.target.value)}>
                <option value="sms">SMS Message</option>
                <option value="whatsapp">WhatsApp Forward</option>
                <option value="email">Email</option>
                <option value="social">Social Media DM</option>
              </select>
            </div>
            <div className="field">
              <label>Message Text (EN / TE / HI)</label>
              <textarea className="textarea" value={messageText} onChange={(e) => setMessageText(e.target.value)} placeholder="Paste the SMS or WhatsApp message here..." />
            </div>
            <button type="submit" id="analyze-phishing-btn" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Scanning...</> : 'Scan URL & Message'}
            </button>
          </form>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={onCompleted} />
      </div>
    </div>
  );
}
