import React, { useEffect, useState } from 'react';
import {
  Activity,
  Download,
  FileSearch,
  Menu,
  QrCode,
  ShieldCheck,
  X,
} from 'lucide-react';
import { api, clearAuth, getStoredUser } from './api';
import { UI_TEXT } from './i18n';
import Sidebar from './components/Sidebar';
import OverviewView from './components/OverviewView';
import MisinformationView from './components/MisinformationView';
import PrePublishView from './components/PrePublishView';
import PaymentFraudView from './components/PaymentFraudView';
import QrSecurityView from './components/QrSecurityView';
import PhishingView from './components/PhishingView';
import ApkAnalyzerView from './components/ApkAnalyzerView';
import ModerationView from './components/ModerationView';
import RagLibraryView from './components/RagLibraryView';
import HistoryView from './components/HistoryView';
import AboutView from './components/AboutView';
import AuthModal from './components/AuthModal';
import ResultPanel from './components/ResultPanel';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [lang, setLang] = useState('en');
  const [user, setUser] = useState(() => getStoredUser());
  const [stats, setStats] = useState(null);
  const [showAuth, setShowAuth] = useState(false);
  const [inspectRecord, setInspectRecord] = useState(null);
  const [toast, setToast] = useState('');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [liveSync, setLiveSync] = useState(true);
  const [installPrompt, setInstallPrompt] = useState(null);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? '' : cur)), 3800);
  };

  const refreshStats = async () => {
    try {
      const s = await api.stats();
      setStats(s);
    } catch {
      // backend may still be starting
    }
  };

  // Initial load + deep-link ?report=<id>
  useEffect(() => {
    refreshStats();
    const params = new URLSearchParams(window.location.search);
    const reportId = params.get('report');
    if (reportId && /^\d+$/.test(reportId)) {
      api
        .getHistoryItem(Number(reportId))
        .then((rec) => setInspectRecord(rec))
        .catch(() => showToast(`Report #${reportId} not found.`));
    }
  }, []);

  // Real-time live sync polling (every 8s) when enabled
  useEffect(() => {
    if (!liveSync) return undefined;
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') {
        refreshStats();
      }
    }, 8000);
    return () => clearInterval(timer);
  }, [liveSync]);

  // Capture PWA Install prompt (Android / Chrome / Edge Desktop)
  useEffect(() => {
    const onBeforeInstall = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener('beforeinstallprompt', onBeforeInstall);
    return () => window.removeEventListener('beforeinstallprompt', onBeforeInstall);
  }, []);

  const handleInstall = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    if (choice && choice.outcome === 'accepted') {
      showToast('TRUTHLENS AI installed on your device!');
    }
    setInstallPrompt(null);
  };

  const handleLogout = () => {
    clearAuth();
    setUser(null);
    showToast('Signed out.');
  };

  const t = UI_TEXT[lang] || UI_TEXT.en;
  const tabTitleMap = {
    overview: t.overview,
    misinformation: t.misinformation,
    prepublish: t.prepublish,
    payment: t.payment,
    qr: t.qr,
    phishing: t.phishing,
    apk: t.apk,
    moderation: t.moderation,
    rag: t.rag,
    history: t.history,
    about: t.about,
  };

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${mobileOpen ? 'open' : ''}`}
        onClick={() => setMobileOpen(false)}
      />

      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        lang={lang}
        setLang={setLang}
        user={user}
        onOpenAuth={() => setShowAuth(true)}
        onLogout={handleLogout}
        pendingModCount={stats?.pending_moderation || 0}
        mobileOpen={mobileOpen}
        closeMobile={() => setMobileOpen(false)}
      />

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle navigation"
            >
              <Menu size={18} />
            </button>
            <div className="topbar-title">{tabTitleMap[activeTab]}</div>
          </div>

          <div className="topbar-right">
            {installPrompt && (
              <button type="button" className="btn btn-secondary btn-sm" onClick={handleInstall}>
                <Download size={13} /> Install App
              </button>
            )}
            <button
              type="button"
              className={`live-sync-btn ${liveSync ? 'active' : ''}`}
              onClick={() => setLiveSync((v) => !v)}
              title="Toggle 8-second real-time dashboard sync"
            >
              <span className="live-dot" />
              {liveSync ? 'Live Sync' : 'Sync Paused'}
            </button>
            <span className="status-chip">
              <ShieldCheck size={13} /> Forensics Ready
            </span>
          </div>
        </header>

        <main className="content-wrap">
          {activeTab === 'overview' && (
            <OverviewView
              stats={stats}
              lang={lang}
              onNavigate={setActiveTab}
              onInspectRecord={setInspectRecord}
            />
          )}
          {activeTab === 'misinformation' && (
            <MisinformationView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'prepublish' && (
            <PrePublishView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'payment' && (
            <PaymentFraudView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'qr' && (
            <QrSecurityView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'phishing' && (
            <PhishingView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'apk' && (
            <ApkAnalyzerView lang={lang} onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'moderation' && (
            <ModerationView
              user={user}
              onOpenAuth={() => setShowAuth(true)}
              onToast={showToast}
              onCompleted={refreshStats}
            />
          )}
          {activeTab === 'rag' && (
            <RagLibraryView onToast={showToast} onCompleted={refreshStats} />
          )}
          {activeTab === 'history' && (
            <HistoryView
              onInspectRecord={setInspectRecord}
              onToast={showToast}
              onCompleted={refreshStats}
            />
          )}
          {activeTab === 'about' && <AboutView />}
        </main>
      </div>

      {/* Mobile Bottom Navigation Bar */}
      <nav className="mobile-bottom-nav" aria-label="Mobile quick navigation">
        <button
          type="button"
          className={`mobile-nav-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <Activity size={18} />
          <span>Home</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${activeTab === 'misinformation' ? 'active' : ''}`}
          onClick={() => setActiveTab('misinformation')}
        >
          <FileSearch size={18} />
          <span>Verify</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${activeTab === 'prepublish' ? 'active' : ''}`}
          onClick={() => setActiveTab('prepublish')}
        >
          <ShieldCheck size={18} />
          <span>Gate</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${activeTab === 'qr' ? 'active' : ''}`}
          onClick={() => setActiveTab('qr')}
        >
          <QrCode size={18} />
          <span>QR</span>
        </button>
        <button
          type="button"
          className={`mobile-nav-btn ${mobileOpen ? 'active' : ''}`}
          onClick={() => setMobileOpen(true)}
        >
          <Menu size={18} />
          <span>More</span>
        </button>
      </nav>

      {showAuth && (
        <AuthModal
          onClose={() => setShowAuth(false)}
          onSuccess={(u) => {
            setUser(u);
            showToast(`Signed in as ${u.full_name}`);
          }}
        />
      )}

      {inspectRecord && (
        <div className="modal-backdrop" onClick={() => setInspectRecord(null)}>
          <div className="modal-card modal-wide" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h2 style={{ fontSize: 17 }}>Full Forensic Report #{inspectRecord.id}</h2>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setInspectRecord(null)}>
                <X size={18} />
              </button>
            </div>
            <ResultPanel
              result={inspectRecord}
              lang={lang}
              onToast={showToast}
              onUpdated={() => { refreshStats(); setInspectRecord(null); }}
            />
          </div>
        </div>
      )}

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
