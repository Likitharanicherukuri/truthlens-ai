import React, { useState } from 'react';
import { X } from 'lucide-react';
import { api, setAuth } from '../api';

export default function AuthModal({ onClose, onSuccess }) {
  const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res =
        mode === 'login'
          ? await api.login({ email, password })
          : await api.register({ email, full_name: fullName, password });
      setAuth(res.access_token, res.user);
      onSuccess(res.user);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = async (demoEmail, demoPass) => {
    setError('');
    setLoading(true);
    try {
      const res = await api.login({ email: demoEmail, password: demoPass });
      setAuth(res.access_token, res.user);
      onSuccess(res.user);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h2 style={{ fontSize: 19 }}>{mode === 'login' ? 'Sign In to TRUTHLENS AI' : 'Create Account'}</h2>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}><X size={17} /></button>
        </div>

        <div className="card-subtle" style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--ink-muted)', marginBottom: 8, textTransform: 'uppercase' }}>
            Quick Demo Access
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              id="demo-user-login"
              className="btn btn-secondary btn-sm"
              disabled={loading}
              onClick={() => quickLogin('student@truthlens.ai', 'truthlens123')}
            >
              Demo Student User
            </button>
            <button
              type="button"
              id="demo-mod-login"
              className="btn btn-primary btn-sm"
              disabled={loading}
              onClick={() => quickLogin('moderator@truthlens.ai', 'moderator123')}
            >
              Demo Moderator
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          {mode === 'register' && (
            <div className="field">
              <label>Full Name</label>
              <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
          )}
          <div className="field">
            <label>Email</label>
            <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="field">
            <label>Password</label>
            <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={6} required />
          </div>
          {error && <div className="callout callout-block" style={{ marginBottom: 12 }}>{error}</div>}
          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div style={{ marginTop: 12, textAlign: 'center', fontSize: 12.5, color: 'var(--ink-secondary)' }}>
          {mode === 'login' ? (
            <>
              Need an account?{' '}
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setMode('register')}>Register</button>
            </>
          ) : (
            <>
              Already registered?{' '}
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setMode('login')}>Sign In</button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
