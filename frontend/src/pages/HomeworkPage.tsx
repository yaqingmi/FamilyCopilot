import { useEffect, useState } from 'react';
import { createHomework, deleteHomework, listHomework, updateHomeworkStatus } from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { HomeworkTask } from '@/api/types';

const STATUS_OPTIONS = ['not_started', 'in_progress', 'completed'];
const PRIORITY_OPTIONS = ['low', 'medium', 'high'];
const STATUS_LABELS: Record<string, string> = {
  not_started: '未开始',
  in_progress: '进行中',
  completed: '已完成',
};
const PRIORITY_LABELS: Record<string, string> = {
  low: '低',
  medium: '中',
  high: '高',
};

export function HomeworkPage() {
  const [tasks, setTasks] = useState<HomeworkTask[]>([]);
  const [filterStatus, setFilterStatus] = useState('');
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    title: '',
    subject: '',
    due_date: '',
    priority: 'medium',
    status: 'not_started',
  });

  const load = async () => {
    try {
      const data = await listHomework({ status: filterStatus || undefined, sort: 'due_date' });
      setTasks(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载任务失败');
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterStatus]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title || !form.subject || !form.due_date) return;
    setError('');
    try {
      await createHomework({ ...form, due_date: new Date(form.due_date).toISOString() });
      setForm({ title: '', subject: '', due_date: '', priority: 'medium', status: 'not_started' });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建任务失败');
    }
  };

  const handleStatus = async (task: HomeworkTask, status: string) => {
    await updateHomeworkStatus(task.task_id, status);
    await load();
  };

  const handleDelete = async (task: HomeworkTask) => {
    await deleteHomework(task.task_id);
    await load();
  };

  return (
    <div>
      <PageTitle title="作业管理" subtitle="跟踪并完成你的作业" />
      {error && <Banner kind="error" message={error} />}

      <Card title="新建作业">
        <form onSubmit={handleCreate} className="form-grid">
          <label className="field">
            <span>标题</span>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          </label>
          <label className="field">
            <span>科目</span>
            <input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} required />
          </label>
          <label className="field">
            <span>截止时间</span>
            <input
              type="datetime-local"
              value={form.due_date}
              onChange={(e) => setForm({ ...form, due_date: e.target.value })}
              required
            />
          </label>
          <label className="field">
            <span>优先级</span>
            <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              {PRIORITY_OPTIONS.map((p) => (
                <option key={p} value={p}>
                  {PRIORITY_LABELS[p]}
                </option>
              ))}
            </select>
          </label>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit">
              添加作业
            </button>
          </div>
        </form>
      </Card>

      <Card
        title="作业列表"
        actions={
          <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">全部状态</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {STATUS_LABELS[s]}
              </option>
            ))}
          </select>
        }
      >
        {tasks.length === 0 ? (
          <EmptyState message="还没有作业，在上方添加第一个任务吧。" />
        ) : (
          <ul className="list">
            {tasks.map((task) => (
              <li key={task.task_id} className="list-item">
                <div className="list-main">
                  <span className={`badge badge-${task.priority}`}>{PRIORITY_LABELS[task.priority] ?? task.priority}</span>
                  <div>
                    <strong>{task.title}</strong>
                    <div className="list-meta">
                      {task.subject} · 截止 {new Date(task.due_date).toLocaleString()}
                    </div>
                  </div>
                </div>
                <div className="list-actions">
                  <select value={task.status} onChange={(e) => handleStatus(task, e.target.value)}>
                    {STATUS_OPTIONS.map((s) => (
                      <option key={s} value={s}>
                        {STATUS_LABELS[s]}
                      </option>
                    ))}
                  </select>
                  <button className="btn btn-ghost btn-danger" onClick={() => handleDelete(task)}>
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
