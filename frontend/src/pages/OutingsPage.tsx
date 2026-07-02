import { useEffect, useState } from 'react';
import { createOuting, deleteOuting, listOutings, suggestOuting } from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { OutingIdea, OutingSuggestion } from '@/api/types';

export function OutingsPage() {
  const [ideas, setIdeas] = useState<OutingIdea[]>([]);
  const [error, setError] = useState('');
  const [suggestion, setSuggestion] = useState<OutingSuggestion | null>(null);
  const [form, setForm] = useState({ name: '', icon: '🎉' });

  const load = async () => {
    try {
      const data = await listOutings();
      setIdeas(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    await createOuting({ name: form.name.trim(), icon: form.icon || '🎉' });
    setForm({ name: '', icon: '🎉' });
    await load();
  };

  const handleDelete = async (idea: OutingIdea) => {
    await deleteOuting(idea.idea_id);
    await load();
  };

  const handleSuggest = async () => {
    setError('');
    try {
      const s = await suggestOuting();
      setSuggestion(s);
    } catch (err) {
      setError(err instanceof Error ? err.message : '推荐失败');
    }
  };

  return (
    <div>
      <PageTitle title="🎉 出去玩的好主意" subtitle="不知道去哪？让我帮你出主意！" />
      {error && <Banner kind="error" message={error} />}

      <Card title="今天玩什么？">
        <div style={{ textAlign: 'center' }}>
          <button className="btn btn-primary" onClick={handleSuggest} disabled={ideas.length === 0}>
            🎲 随机推荐一个
          </button>
          {suggestion && (
            <div className="suggestion-result">
              {suggestion.proposer ? (
                <>
                  {suggestion.proposer.emoji}
                  {suggestion.proposer.badge} {suggestion.proposer.name} 提议去
                </>
              ) : (
                '今天去'
              )}
              「{suggestion.idea.icon} {suggestion.idea.name}」！
            </div>
          )}
        </div>
      </Card>

      <Card
        title="点子清单"
        actions={
          <form onSubmit={handleAdd} style={{ display: 'flex', gap: '0.5rem' }}>
            <input
              value={form.icon}
              onChange={(e) => setForm({ ...form, icon: e.target.value })}
              style={{ width: 56, textAlign: 'center' }}
              maxLength={4}
            />
            <input
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="添加新点子"
              style={{ width: 140 }}
            />
            <button className="btn btn-ghost" type="submit">
              添加
            </button>
          </form>
        }
      >
        {ideas.length === 0 ? (
          <EmptyState message="还没有点子，添加一个吧。" />
        ) : (
          <div className="fun-grid">
            {ideas.map((idea) => (
              <div key={idea.idea_id} className="fun-card" onClick={() => handleDelete(idea)} title="点击删除">
                <span className="fun-icon">{idea.icon}</span>
                <span>{idea.name}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
