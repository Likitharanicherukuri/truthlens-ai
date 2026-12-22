import React from 'react';
import {
  Activity,
  BookOpen,
  FileSearch,
  History,
  Info,
  LogIn,
  LogOut,
  PackageSearch,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Wallet,
  Scale,
} from 'lucide-react';
import { UI_TEXT } from '../i18n';

export default function Sidebar({
  activeTab,
  setActiveTab,
  lang,
  setLang,
  user,
  onOpenAuth,
  onLogout,
  pendingModCount,
  mobileOpen,
  closeMobile,
}) {
  const t = UI_TEXT[lang] || UI_TEXT.en;

  const groups = [
    {
      label: 'Workspace',
      items: [
        { id: 'overview', label: t.overview, icon: Activity },
        { id: 'prepublish', label: t.prepublish, icon: ShieldCheck },
      ],
    },
    {
      label: 'Detection Modules',
      items: [
        { id: 'misinformation', label: t.misinformation, icon: FileSearch },
        { id: 'payment', label: t.payment, icon: Wallet },
        { id: 'qr', label: t.qr, icon: QrCode },
        { id: 'phishing', label: t.phishing, icon: ShieldAlert },
        { id: 'apk', label: t.apk, icon: Smartphone },
      ],
    },
    {
      label: 'Governance & Records',
      items: [
        { id: 'moderation', label: t.moderation, icon: Scale, badge: pendingModCount },
        { id: 'rag', label: t.rag, icon: BookOpen },
        { id: 'history', label: t.history, icon: History },
        { id: 'about', label: t.about, icon: Info },
      ],
    },
  ];

  const handleSelect = (id) => {
    setActiveTab(id);
    closeMobile();
  };

  return (
    <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="sidebar-brand">
        <div className="brand-mark">
          <PackageSearch size={20} strokeWidth={2.3} />
        </div>
        <div>
          <div className="brand-name">TRUTHLENS AI</div>
          <div className="brand-sub">{t.brandSub}</div>
        </div>
      </div>

      {groups.map((g) => (
        <div key={g.label}>
          <div className="nav-section-label">{g.label}</div>
          <nav className="nav-list" aria-label={g.label}>
            {g.items.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  id={`nav-${item.id}`}
                  type="button"
                  className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
                  onClick={() => handleSelect(item.id)}
                >
                  <Icon size={16} strokeWidth={2} />
                  <span>{item.label}</span>
                  {item.badge > 0 && <span className="nav-badge">{item.badge}</span>}
                </button>
              );
            })}
          </nav>
        </div>
      ))}

      <div className="sidebar-footer">
        <div className="lang-switch" role="group" aria-label="Language switcher">
          {[
            { code: 'en', label: 'EN' },
            { code: 'te', label: 'తెలుగు' },
            { code: 'hi', label: 'हिन्दी' },
          ].map((l) => (
            <button
              key={l.code}
              type="button"
              id={`lang-${l.code}`}
              className={`lang-btn ${lang === l.code ? 'active' : ''}`}
              onClick={() => setLang(l.code)}
            >
              {l.label}
            </button>
          ))}
        </div>

        {user ? (
          <div className="user-card">
            <div className="user-meta">
              <div className="user-name">{user.full_name}</div>
              <div className="user-role">{user.role}</div>
            </div>
            <button type="button" className="btn btn-ghost btn-sm" onClick={onLogout} title={t.signOut}>
              <LogOut size={15} />
            </button>
          </div>
        ) : (
          <button type="button" id="sidebar-signin-btn" className="btn btn-secondary" onClick={onOpenAuth}>
            <LogIn size={15} />
            {t.signIn}
          </button>
        )}
      </div>
    </aside>
  );
}
