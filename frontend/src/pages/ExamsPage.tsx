import { useEffect, useState } from 'react';
import { createExam, getExamTrends, listExams, recordExamResult } from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { Exam, ExamTrend } from '@/api/types';

export function ExamsPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [trend, setTrend] = useState<ExamTrend | null>(null);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ subject: '', exam_date: '', scope: '', target_score: 90 });

  const load = async () => {
    try {
      const data = await listExams();
      setExams(data.items);
      const t = await getExamTrends();
      setTrend(t);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载考试失败');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.subject || !form.exam_date || !form.scope) return;
    setError('');
    try {
      await createExam({
        subject: form.subject,
        exam_date: new Date(form.exam_date).toISOString(),
        scope: form.scope,
        target_score: Number(form.target_score),
      });
      setForm({ subject: '', exam_date: '', scope: '', target_score: 90 });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建考试失败');
    }
  };

  const handleResult = async (exam: Exam) => {
    const input = window.prompt(`请输入「${exam.subject}」的实际得分：`);
    if (input === null) return;
    const score = Number(input);
    if (Number.isNaN(score)) return;
    await recordExamResult(exam.exam_id, score, '');
    await load();
  };

  return (
    <div>
      <PageTitle title="考试管理" subtitle="规划考试并跟踪成绩" />
      {error && <Banner kind="error" message={error} />}

      {trend && trend.count > 0 && (
        <Card title="成绩概览">
          <div className="stat-row">
            <div className="stat">
              <span className="stat-value">{trend.count}</span>
              <span className="stat-label">已出成绩考试</span>
            </div>
            <div className="stat">
              <span className="stat-value">{trend.average_score ?? '—'}</span>
              <span className="stat-label">平均分</span>
            </div>
          </div>
        </Card>
      )}

      <Card title="新建考试">
        <form onSubmit={handleCreate} className="form-grid">
          <label className="field">
            <span>科目</span>
            <input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} required />
          </label>
          <label className="field">
            <span>考试时间</span>
            <input
              type="datetime-local"
              value={form.exam_date}
              onChange={(e) => setForm({ ...form, exam_date: e.target.value })}
              required
            />
          </label>
          <label className="field">
            <span>考试范围</span>
            <input value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })} required />
          </label>
          <label className="field">
            <span>目标分数</span>
            <input
              type="number"
              min={0}
              max={100}
              value={form.target_score}
              onChange={(e) => setForm({ ...form, target_score: Number(e.target.value) })}
            />
          </label>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit">
              添加考试
            </button>
          </div>
        </form>
      </Card>

      <Card title="即将与过往考试">
        {exams.length === 0 ? (
          <EmptyState message="还没有考试，在上方规划第一场考试吧。" />
        ) : (
          <ul className="list">
            {exams.map((exam) => (
              <li key={exam.exam_id} className="list-item">
                <div className="list-main">
                  <div>
                    <strong>{exam.subject}</strong>
                    <div className="list-meta">
                      {new Date(exam.exam_date).toLocaleDateString()} · {exam.scope} · 目标 {exam.target_score}
                    </div>
                  </div>
                </div>
                <div className="list-actions">
                  {exam.actual_score !== null ? (
                    <span className="badge badge-medium">得分 {exam.actual_score}</span>
                  ) : (
                    <button className="btn btn-ghost" onClick={() => handleResult(exam)}>
                      录入成绩
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
