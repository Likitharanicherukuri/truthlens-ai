import React, { useState } from 'react';
import { FileSearch, Image as ImageIcon, Mic, Video } from 'lucide-react';
import { api } from '../api';
import ResultPanel from './ResultPanel';

export default function MisinformationView({ lang, onToast, onCompleted }) {
  const [headline, setHeadline] = useState('');
  const [text, setText] = useState('');
  const [claimedDate, setClaimedDate] = useState('2026-12-22');
  const [sourceUrl, setSourceUrl] = useState('');
  const [language, setLanguage] = useState('auto');
  const [imageFile, setImageFile] = useState(null);
  const [audioFile, setAudioFile] = useState(null);
  const [videoFile, setVideoFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const presets = [
    {
      label: 'EN Fake Claim (Laptops)',
      headline: 'Free Laptops for All Engineering Students',
      text: 'URGENT! Government announced free laptops for all engineering students click link immediately and share to 10 groups!',
    },
    {
      label: 'Telugu Real (IMD Weather)',
      headline: 'తీర ప్రాంత వర్ష సూచన',
      text: 'భారత వాతావరణ శాఖ రాబోయే 48 గంటల్లో తేలికపాటి వర్షాలు కురిసే అవకాశం ఉందని తెలిపింది.',
    },
    {
      label: 'Hindi Scam (Free 5G)',
      headline: 'फ्री 5G रिचार्ज ऑफर',
      text: 'ब्रेकिंग न्यूज! सभी को मुफ्त 5G रिचार्ज मिल रहा है तुरंत लिंक क्लिक करें और 10 ग्रुप में शेयर करें!',
    },
    {
      label: 'Conflicting Evidence Demo',
      headline: 'Nationwide Transport Strike Reports',
      text: 'Breaking reports claim transport strike will trigger nationwide rail shutdown tomorrow morning.',
    },
  ];

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!text.trim() && !headline.trim() && !imageFile && !audioFile && !videoFile) {
      onToast('Provide text, image, audio, or video to analyze.');
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('headline', headline);
      fd.append('text', text);
      fd.append('claimed_date', claimedDate);
      fd.append('source_url', sourceUrl);
      fd.append('language', language);
      fd.append('prepublish', 'false');
      if (imageFile) fd.append('image', imageFile);
      if (audioFile) fd.append('audio', audioFile);
      if (videoFile) fd.append('video', videoFile);
      const res = await api.analyzeMultimodal(fd);
      setResult(res);
      onCompleted && onCompleted();
    } catch (err) {
      onToast(`Analysis error: ${err.message}`);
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
      onToast(`Sample error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Module 1 — Multimodal Misinformation Lab</h1>
          <p>
            Combines English/Telugu/Hindi text ML, FSDUF-inspired sentiment manipulation &amp; uncertainty estimation, RAG evidence verification, ELA image forensics, historical pHash reuse detection, and audio/video signal checks.
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="card">
          <div className="card-title"><FileSearch size={16} /> Submit News Content / Media</div>

          <div style={{ marginBottom: 14 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Load Example Claims
            </div>
            <div className="sample-bar" style={{ marginTop: 0 }}>
              {presets.map((p) => (
                <button
                  key={p.label}
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => { setHeadline(p.headline); setText(p.text); }}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleAnalyze}>
            <div className="field">
              <label>Headline (optional)</label>
              <input className="input" value={headline} onChange={(e) => setHeadline(e.target.value)} placeholder="e.g., Breaking news headline..." />
            </div>

            <div className="field">
              <label>News Text / Claim (English, Telugu, Hindi, Tenglish, Hinglish)</label>
              <textarea className="textarea" value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste article text, WhatsApp forward, or claim to verify..." />
            </div>

            <div className="grid-2">
              <div className="field">
                <label>Claimed Event Date</label>
                <input className="input" type="date" value={claimedDate} onChange={(e) => setClaimedDate(e.target.value)} />
              </div>
              <div className="field">
                <label>Language</label>
                <select className="select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="auto">Auto-detect (EN / TE / HI)</option>
                  <option value="en">English</option>
                  <option value="te">Telugu (తెలుగు)</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                </select>
              </div>
            </div>

            <div className="field">
              <label>Source URL (optional)</label>
              <input className="input" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} placeholder="https://..." />
            </div>

            <div className="grid-3" style={{ marginBottom: 14 }}>
              <label className="dropzone" style={{ padding: 12 }}>
                <ImageIcon size={18} />
                <span style={{ fontSize: 12, fontWeight: 600 }}>{imageFile ? imageFile.name : 'Image'}</span>
                <input type="file" accept="image/*" hidden onChange={(e) => setImageFile(e.target.files?.[0] || null)} />
              </label>
              <label className="dropzone" style={{ padding: 12 }}>
                <Mic size={18} />
                <span style={{ fontSize: 12, fontWeight: 600 }}>{audioFile ? audioFile.name : 'Audio'}</span>
                <input type="file" accept="audio/*" hidden onChange={(e) => setAudioFile(e.target.files?.[0] || null)} />
              </label>
              <label className="dropzone" style={{ padding: 12 }}>
                <Video size={18} />
                <span style={{ fontSize: 12, fontWeight: 600 }}>{videoFile ? videoFile.name : 'Video'}</span>
                <input type="file" accept="video/*" hidden onChange={(e) => setVideoFile(e.target.files?.[0] || null)} />
              </label>
            </div>

            <button type="submit" id="run-multimodal-btn" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              {loading ? <><span className="spinner" /> Analyzing...</> : 'Verify & Run Forensic Analysis'}
            </button>
          </form>

          <div style={{ borderTop: '1px solid var(--border)', marginTop: 16, paddingTop: 12 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
              Run Real Bundled Media Samples
            </div>
            <div className="sample-bar" style={{ marginTop: 0 }}>
              <button type="button" className="btn btn-secondary btn-sm" disabled={loading} onClick={() => runSample('flood_archive')}>
                2022 Flood Reuse Image
              </button>
              <button type="button" className="btn btn-secondary btn-sm" disabled={loading} onClick={() => runSample('audio_clip')}>
                Audio Signal Sample
              </button>
              <button type="button" className="btn btn-secondary btn-sm" disabled={loading} onClick={() => runSample('video_clip')}>
                Video Keyframe Sample
              </button>
            </div>
          </div>
        </div>

        <ResultPanel result={result} lang={lang} onToast={onToast} onUpdated={onCompleted} />
      </div>
    </div>
  );
}
