import { useEffect, useState } from 'react';
import { getProfile, updateProfile } from '@/api/services';
import { useAuth } from '@/auth/AuthContext';
import { Banner, Card, PageTitle } from '@/components/ui';
import type { Profile } from '@/api/types';

export function ProfilePage() {
  const { user } = useAuth();
  const isStudent = user?.role === 'student';
  const [form, setForm] = useState<Profile>({
    user_id: '',
    age: null,
    gender: '',
    occupation: '',
    grade: '',
    school: '',
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: 'success' | 'error'; message: string } | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const data = await getProfile();
        setForm({
          user_id: data.user_id,
          age: data.age,
          gender: data.gender ?? '',
          occupation: data.occupation ?? '',
          grade: data.grade ?? '',
          school: data.school ?? '',
        });
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFeedback(null);
    try {
      await updateProfile({
        age: form.age ? Number(form.age) : null,
        gender: form.gender || null,
        occupation: form.occupation || null,
        grade: isStudent ? form.grade || null : null,
        school: isStudent ? form.school || null : null,
      });
      setFeedback({ kind: 'success', message: '个人信息已保存。' });
    } catch (err) {
      setFeedback({ kind: 'error', message: err instanceof Error ? err.message : '保存失败' });
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="page-center">加载中…</div>;

  return (
    <div>
      <PageTitle title="个人信息" subtitle="管理你的个人资料" />
      {feedback && <Banner kind={feedback.kind} message={feedback.message} />}

      <Card title="账户信息">
        <div className="account-info">
          <div className="account-row">
            <span className="account-label">用户名</span>
            <span className="account-value">{user?.username}</span>
          </div>
          <div className="account-row">
            <span className="account-label">邮箱</span>
            <span className="account-value">
              {user?.email}
              {user?.email_verified ? (
                <span className="badge badge-low" style={{ marginLeft: '0.5rem' }}>已验证</span>
              ) : (
                <span className="badge badge-medium" style={{ marginLeft: '0.5rem' }}>未验证</span>
              )}
            </span>
          </div>
        </div>
      </Card>

      <Card title="基本信息">
        <form onSubmit={handleSave} className="form-grid">
          <label className="field">
            <span>年龄</span>
            <input
              type="number"
              min={5}
              max={120}
              value={form.age ?? ''}
              onChange={(e) => setForm({ ...form, age: e.target.value ? Number(e.target.value) : null })}
            />
          </label>

          <label className="field">
            <span>性别</span>
            <select value={form.gender ?? ''} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
              <option value="">请选择…</option>
              <option value="male">男</option>
              <option value="female">女</option>
              <option value="other">其他</option>
            </select>
          </label>

          <label className="field">
            <span>职业</span>
            <input
              value={form.occupation ?? ''}
              onChange={(e) => setForm({ ...form, occupation: e.target.value })}
              placeholder="例如：学生"
            />
          </label>

          {isStudent && (
            <>
              <label className="field">
                <span>年级</span>
                <input
                  value={form.grade ?? ''}
                  onChange={(e) => setForm({ ...form, grade: e.target.value })}
                  placeholder="例如：四年级"
                />
              </label>
              <label className="field">
                <span>学校</span>
                <input
                  value={form.school ?? ''}
                  onChange={(e) => setForm({ ...form, school: e.target.value })}
                  placeholder="学校名称"
                />
              </label>
            </>
          )}

          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={saving}>
              {saving ? '保存中…' : '保存修改'}
            </button>
          </div>
        </form>
      </Card>
    </div>
  );
}
