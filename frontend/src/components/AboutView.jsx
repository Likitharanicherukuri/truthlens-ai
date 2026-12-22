import React from 'react';
import { GraduationCap, ShieldCheck } from 'lucide-react';

export default function AboutView() {
  const papers = [
    {
      year: '2024',
      venue: 'IEEE Access',
      title: 'Multimodal Fake News Detection Based on Contrastive Learning and Similarity Fusion',
      adopted: 'Cross-modal text–image similarity alignment baseline concepts.',
    },
    {
      year: '2025',
      venue: 'IEEE TKDE',
      title: 'Early Detection of Multimodal Fake News via Reinforced Propagation Path Generation (RPPG-Fake)',
      adopted: 'Conceptual early-detection signal (social propagation kept optional).',
    },
    {
      year: '2025',
      venue: 'IEEE Access',
      title: 'CroMe: Multimodal Fake News Detection Using Cross-Modal Tri-Transformer and Metric Learning',
      adopted: 'Primary research baseline framing intra-modal and inter-modal inconsistency.',
    },
    {
      year: '2025',
      venue: 'IEEE Access',
      title: 'Toward Explainable Multimodal Fake News Detection: Fusion of Prompt Learning and AutoML',
      adopted: 'Human-readable explainable verdicts extended with claim-wise RAG citations.',
    },
    {
      year: '2026',
      venue: 'IEEE TMM',
      title: 'Fact-Sentiment Dual Uncertainty Framework (FSDUF) for Multimodal Fake News Detection',
      adopted: 'Sentiment-manipulation & uncertainty-aware gating (HOLD when evidence conflicts).',
    },
  ];

  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1>TRUTHLENS AI — Project Information</h1>
          <p>Intelligent Multimodal Fraud and Misinformation Detection System · Application-Based (40%)</p>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title"><GraduationCap size={17} /> Academic Team — Batch 17</div>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">Institution</div>
              <div className="kv-val" style={{ fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Vignan's Institute of Engineering for Women (A)</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Department</div>
              <div className="kv-val" style={{ fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Advanced Computer Science Engineering</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Project Supervisor</div>
              <div className="kv-val" style={{ fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Ms. J. Harini Nayana (Associate Professor)</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Students (Batch 17)</div>
              <div className="kv-val" style={{ fontFamily: 'var(--font-sans)', fontWeight: 600 }}>
                Palla Revathi (23NM1A4439)<br />Cherukuri Likitha Rani (23NM1A4407)
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-title"><ShieldCheck size={17} /> Mapped SDGs &amp; Core Safeguards</div>
          <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
            <span className="badge badge-HOLD">SDG 4 — Quality Education</span>
            <span className="badge badge-ALLOW">SDG 8 — Decent Work &amp; Economic Growth</span>
          </div>
          <ul style={{ margin: 0, paddingLeft: 18, color: 'var(--ink-secondary)', fontSize: 12.8, lineHeight: 1.7 }}>
            <li><strong>Payment safeguard:</strong> Screenshot analysis detects editing cues only; it never claims bank credit is verified.</li>
            <li><strong>Media safeguard:</strong> Manipulation/ELA indicators alone do not prove misinformation without context and evidence.</li>
            <li><strong>Uncertainty safeguard:</strong> Insufficient or conflicting evidence routes to <em>HOLD / Human Review</em> instead of auto-blocking.</li>
          </ul>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Referenced IEEE Literature Baseline</div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Year</th>
                <th>Journal</th>
                <th>Paper Title</th>
                <th>How TRUTHLENS AI Builds On It</th>
              </tr>
            </thead>
            <tbody>
              {papers.map((p) => (
                <tr key={p.title}>
                  <td className="mono">{p.year}</td>
                  <td><span className="badge badge-muted">{p.venue}</span></td>
                  <td style={{ fontWeight: 600, fontSize: 12.8 }}>{p.title}</td>
                  <td style={{ fontSize: 12.3, color: 'var(--ink-secondary)' }}>{p.adopted}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
