import { useEffect, useState } from 'react';
import { addFamilyComment, createFamilyTask, listFamilyLinks } from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { FamilyTask } from '@/api/types';

interface TaskWithComments extends FamilyTask {
  comments: { id: string; content: string }[];
}

export function FamilyPage() {
  const [tasks, setTasks] = useState<TaskWithComments[]>([]);
  const [links, setLinks] = useState<{ link_id: string; student_user_id: string; guardian_user_id: string }[]>([]);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ title: '', assignee_user_id: '', due_date: '' });

  const loadLinks = async () => {
    try {
      const data = await listFamilyLinks();
      setLinks(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载家庭关联失败');
    }
  };

  useEffect(() => {
    void loadLinks();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title || !form.assignee_user_id || !form.due_date) return;
    setError('');
    try {
      const task = await createFamilyTask({
        title: form.title,
        assignee_user_id: form.assignee_user_id,
        due_date: new Date(form.due_date).toISOString(),
      });
      setTasks((prev) => [{ ...task, comments: [] }, ...prev]);
      setForm({ title: '', assignee_user_id: '', due_date: '' });
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建任务失败');
    }
  };

  const handleComment = async (task: TaskWithComments) => {
    const content = window.prompt('添加评论：');
    if (!content) return;
    const comment = await addFamilyComment(task.task_id, content);
    setTasks((prev) =>
      prev.map((t) =>
        t.task_id === task.task_id
          ? { ...t, comments: [...t.comments, { id: comment.comment_id, content: comment.content }] }
          : t,
      ),
    );
  };

  return (
    <div>
      <PageTitle title="家庭协调" subtitle="分配任务，与家人协作" />
      {error && <Banner kind="error" message={error} />}

      <Card title="家庭关联">
        {links.length === 0 ? (
          <EmptyState message="还没有家庭关联。家长可以在自己的账号中绑定学生。" />
        ) : (
          <ul className="list">
            {links.map((link) => (
              <li key={link.link_id} className="list-item">
                <div className="list-main">
                  <div>
                    <strong>家长：</strong> {link.guardian_user_id}
                    <div className="list-meta">学生：{link.student_user_id}</div>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="分配家庭任务">
        <form onSubmit={handleCreate} className="form-grid">
          <label className="field">
            <span>标题</span>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          </label>
          <label className="field">
            <span>指派给（用户 ID）</span>
            <input
              value={form.assignee_user_id}
              onChange={(e) => setForm({ ...form, assignee_user_id: e.target.value })}
              placeholder="usr_xxxxxxxx"
              required
            />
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
          <div className="form-actions">
            <button className="btn btn-primary" type="submit">
              分配任务
            </button>
          </div>
        </form>
      </Card>

      <Card title="本次创建的任务">
        {tasks.length === 0 ? (
          <EmptyState message="你分配的任务会显示在这里。" />
        ) : (
          <ul className="list">
            {tasks.map((task) => (
              <li key={task.task_id} className="list-item list-column">
                <div className="list-main">
                  <div>
                    <strong>{task.title}</strong>
                    <div className="list-meta">
                      指派给 {task.assignee_user_id} · 截止 {new Date(task.due_date).toLocaleString()}
                    </div>
                  </div>
                  <button className="btn btn-ghost" onClick={() => handleComment(task)}>
                    评论
                  </button>
                </div>
                {task.comments.length > 0 && (
                  <ul className="comment-list">
                    {task.comments.map((c) => (
                      <li key={c.id}>💬 {c.content}</li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
