import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';
import { Banner } from '@/components/ui';
import {
  forgotPassword,
  registerAccount,
  resendCode,
  resetPassword,
  verifyEmail,
} from '@/api/client';

type Mode = 'login' | 'register' | 'verify' | 'forgot' | 'reset';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState<Mode>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const clearMsg = () => {
    setError('');
    setNotice('');
  };

  const showDevCode = (devCode?: string) => {
    if (devCode) setNotice(`验证码已发送。开发模式验证码：${devCode}`);
    else setNotice('验证码已发送，请查收邮箱。');
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMsg();
    setBusy(true);
    try {
      await login(username.trim(), password);
      navigate('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : '登录失败');
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMsg();
    if (!/^[A-Za-z0-9_]{3,50}$/.test(username.trim())) {
      setError('用户名只能包含字母、数字和下划线，长度 3-50 位（不支持中文）。');
      return;
    }
    if (password.length < 6) {
      setError('密码至少需要 6 位。');
      return;
    }
    if (password !== confirmPassword) {
      setError('两次输入的密码不一致。');
      return;
    }
    setBusy(true);
    try {
      const res = await registerAccount(username.trim(), email.trim(), password);
      setMode('verify');
      setConfirmPassword('');
      showDevCode(res.dev_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : '注册失败');
    } finally {
      setBusy(false);
    }
  };

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMsg();
    setBusy(true);
    try {
      await verifyEmail(email.trim(), code.trim());
      setMode('login');
      setNotice('邮箱验证成功，请登录。');
      setCode('');
    } catch (err) {
      setError(err instanceof Error ? err.message : '验证失败');
    } finally {
      setBusy(false);
    }
  };

  const handleResend = async () => {
    clearMsg();
    try {
      const res = await resendCode(email.trim());
      showDevCode(res.dev_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : '发送失败');
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMsg();
    setBusy(true);
    try {
      const res = await forgotPassword(email.trim());
      setMode('reset');
      showDevCode(res.dev_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : '发送失败');
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMsg();
    if (password.length < 6) {
      setError('新密码至少需要 6 位。');
      return;
    }
    if (password !== confirmPassword) {
      setError('两次输入的密码不一致。');
      return;
    }
    setBusy(true);
    try {
      await resetPassword(email.trim(), code.trim(), password);
      setMode('login');
      setNotice('密码已重置，请用新密码登录。');
      setPassword('');
      setConfirmPassword('');
      setCode('');
    } catch (err) {
      setError(err instanceof Error ? err.message : '重置失败');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-screen">
      <div className="auth-card">
        <div className="auth-brand">
          <span className="auth-logo">🐵</span>
          <h1>FamilyCopilot</h1>
          <p>让家庭学习更简单。</p>
        </div>

        {error && <Banner kind="error" message={error} />}
        {notice && <Banner kind="info" message={notice} />}

        {mode === 'login' && (
          <form onSubmit={handleLogin} className="auth-form">
            <label className="field">
              <span>用户名或邮箱</span>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="输入用户名或邮箱"
                autoComplete="username"
              />
            </label>
            <label className="field">
              <span>密码</span>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
              />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
              {busy ? '登录中…' : '登录'}
            </button>
            <div className="auth-links">
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('register'); }}>
                注册新账号
              </button>
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('forgot'); }}>
                忘记密码？
              </button>
            </div>
          </form>
        )}

        {mode === 'register' && (
          <form onSubmit={handleRegister} className="auth-form">
            <label className="field">
              <span>用户名</span>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                pattern="[A-Za-z0-9_]+"
                title="只能包含字母、数字和下划线"
                placeholder="字母 / 数字 / 下划线"
              />
              <small className="field-hint">用户名只能包含字母、数字和下划线（不支持中文），长度 3-50 位。</small>
            </label>
            <label className="field">
              <span>邮箱</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </label>
            <label className="field">
              <span>密码（至少 6 位）</span>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
            <label className="field">
              <span>确认密码</span>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="再次输入密码"
              />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
              {busy ? '提交中…' : '注册并发送验证码'}
            </button>
            <div className="auth-links">
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('login'); }}>
                返回登录
              </button>
            </div>
          </form>
        )}

        {mode === 'verify' && (
          <form onSubmit={handleVerify} className="auth-form">
            <label className="field">
              <span>邮箱</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </label>
            <label className="field">
              <span>邮箱验证码</span>
              <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="6 位验证码" />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
              {busy ? '验证中…' : '验证邮箱'}
            </button>
            <div className="auth-links">
              <button type="button" className="auth-link" onClick={handleResend}>
                重新发送验证码
              </button>
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('login'); }}>
                返回登录
              </button>
            </div>
          </form>
        )}

        {mode === 'forgot' && (
          <form onSubmit={handleForgot} className="auth-form">
            <label className="field">
              <span>注册邮箱</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
              {busy ? '发送中…' : '发送重置码'}
            </button>
            <div className="auth-links">
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('login'); }}>
                返回登录
              </button>
            </div>
          </form>
        )}

        {mode === 'reset' && (
          <form onSubmit={handleReset} className="auth-form">
            <label className="field">
              <span>邮箱</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </label>
            <label className="field">
              <span>重置码</span>
              <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="6 位验证码" />
            </label>
            <label className="field">
              <span>新密码（至少 6 位）</span>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
            <label className="field">
              <span>确认新密码</span>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="再次输入新密码"
              />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
              {busy ? '重置中…' : '重置密码'}
            </button>
            <div className="auth-links">
              <button type="button" className="auth-link" onClick={() => { clearMsg(); setMode('login'); }}>
                返回登录
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
