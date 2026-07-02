import { useEffect, useState } from 'react';
import { checkConflict, createSchedule, deleteSchedule, listSchedules } from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { ScheduleItem } from '@/api/types';

const TYPE_OPTIONS = ['study', 'family', 'break'];
const TYPE_LABELS: Record<string, string> = {
  study: '学习',
  family: '家庭',
  break: '休息',
};

export function SchedulePage() {
  const [items, setItems] = useState<ScheduleItem[]>([]);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [form, setForm] = useState({
    type: 'study',
    title: '',
    start_time: '',
    end_time: '',
    reminder_minutes: 15,
  });

  const load = async () => {
    try {
      const data = await listSchedules();
      setItems(data.items.sort((a, b) => a.start_time.localeCompare(b.start_time)));
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载日程失败');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title || !form.start_time || !form.end_time) return;
    setError('');
    setInfo('');
    const startIso = new Date(form.start_time).toISOString();
    const endIso = new Date(form.end_time).toISOString();
    try {
      const conflict = await checkConflict(startIso, endIso);
      if (conflict.has_conflict) {
        setInfo(`注意：与「${conflict.conflicts.map((c) => c.title).join('、')}」时间冲突。`);
      }
      await createSchedule({
        type: form.type,
        title: form.title,
        start_time: startIso,
        end_time: endIso,
        reminder_minutes: Number(form.reminder_minutes),
      });
      setForm({ type: 'study', title: '', start_time: '', end_time: '', reminder_minutes: 15 });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建日程失败');
    }
  };

  const handleDelete = async (item: ScheduleItem) => {
    await deleteSchedule(item.item_id);
    await load();
  };

  return (
    <div>
      <PageTitle title="时间安排" subtitle="安排学习时间块、家庭活动和休息" />
      {error && <Banner kind="error" message={error} />}
      {info && <Banner kind="info" message={info} />}

      <Card title="新建日程">
        <form onSubmit={handleCreate} className="form-grid">
          <label className="field">
            <span>类型</span>
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              {TYPE_OPTIONS.map((t) => (
                <option key={t} value={t}>
                  {TYPE_LABELS[t]}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>标题</span>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          </label>
          <label className="field">
            <span>开始时间</span>
            <input
              type="datetime-local"
              value={form.start_time}
              onChange={(e) => setForm({ ...form, start_time: e.target.value })}
              required
            />
          </label>
          <label className="field">
            <span>结束时间</span>
            <input
              type="datetime-local"
              value={form.end_time}
              onChange={(e) => setForm({ ...form, end_time: e.target.value })}
              required
            />
          </label>
          <label className="field">
            <span>提醒（分钟）</span>
            <input
              type="number"
              min={0}
              value={form.reminder_minutes}
              onChange={(e) => setForm({ ...form, reminder_minutes: Number(e.target.value) })}
            />
          </label>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit">
              添加日程
            </button>
          </div>
        </form>
      </Card>

      <Card title="我的日程">
        {items.length === 0 ? (
          <EmptyState message="还没有日程安排。" />
        ) : (
          <ul className="list">
            {items.map((item) => (
              <li key={item.item_id} className="list-item">
                <div className="list-main">
                  <span className={`badge badge-${item.type === 'study' ? 'high' : 'low'}`}>{TYPE_LABELS[item.type] ?? item.type}</span>
                  <div>
                    <strong>{item.title}</strong>
                    <div className="list-meta">
                      {new Date(item.start_time).toLocaleString()} – {new Date(item.end_time).toLocaleTimeString()}
                    </div>
                  </div>
                </div>
                <div className="list-actions">
                  <button className="btn btn-ghost btn-danger" onClick={() => handleDelete(item)}>
                    删除
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
