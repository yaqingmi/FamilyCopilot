import { useEffect, useState } from 'react';
import {
  changeFlowers,
  createRewardMember,
  deleteRewardMember,
  listRewardMembers,
  pickMember,
} from '@/api/services';
import { Banner, Card, EmptyState, PageTitle } from '@/components/ui';
import type { PickResult, RewardMember } from '@/api/types';

function formatReward(count: number): string {
  if (count <= 0) return '还没有小红花哦~';
  const crowns = Math.floor(count / 100);
  const stars = Math.floor((count % 100) / 10);
  const flowers = count % 10;
  return '👑'.repeat(crowns) + '⭐'.repeat(stars) + '🌸'.repeat(flowers);
}

export function RewardsPage() {
  const [members, setMembers] = useState<RewardMember[]>([]);
  const [error, setError] = useState('');
  const [newName, setNewName] = useState('');
  const [picked, setPicked] = useState<PickResult | null>(null);
  const [picking, setPicking] = useState(false);

  const load = async () => {
    try {
      const data = await listRewardMembers();
      setMembers(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleFlower = async (m: RewardMember, delta: number) => {
    const updated = await changeFlowers(m.member_id, delta);
    setMembers((prev) => prev.map((x) => (x.member_id === m.member_id ? updated : x)));
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    await createRewardMember({ name: newName.trim() });
    setNewName('');
    await load();
  };

  const handleDelete = async (m: RewardMember) => {
    await deleteRewardMember(m.member_id);
    await load();
  };

  const handlePick = async () => {
    setPicking(true);
    setPicked(null);
    // 简单的抽选动画：快速轮播几次再定格
    let ticks = 0;
    const timer = setInterval(() => {
      setPicked(members[Math.floor(Math.random() * members.length)] as unknown as PickResult);
      ticks += 1;
      if (ticks > 8) clearInterval(timer);
    }, 120);
    try {
      const result = await pickMember();
      setTimeout(() => {
        clearInterval(timer);
        setPicked(result);
        setPicking(false);
      }, 1100);
    } catch (err) {
      clearInterval(timer);
      setPicking(false);
      setError(err instanceof Error ? err.message : '抽选失败');
    }
  };

  return (
    <div>
      <PageTitle title="🌸 小红花奖励榜" subtitle="表现好就奖励一朵小红花吧！" />
      {error && <Banner kind="error" message={error} />}

      <Card
        title="奖励榜"
        actions={
          <form onSubmit={handleAdd} style={{ display: 'flex', gap: '0.5rem' }}>
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="添加成员名字"
              style={{ width: 140 }}
            />
            <button className="btn btn-ghost" type="submit">
              添加
            </button>
          </form>
        }
      >
        {members.length === 0 ? (
          <EmptyState message="还没有成员，先添加一个吧。" />
        ) : (
          <div className="reward-grid">
            {members.map((m) => (
              <div key={m.member_id} className="reward-card">
                <div className="reward-avatar">{m.emoji}</div>
                <div className="reward-name">
                  {m.badge} {m.name}
                </div>
                <div className="reward-flowers">{formatReward(m.flowers)}</div>
                <div className="reward-total">共 {m.flowers} 朵</div>
                <div className="reward-actions">
                  <button className="btn btn-primary" onClick={() => handleFlower(m, 1)}>
                    🌸 +1
                  </button>
                  <button className="btn btn-ghost" onClick={() => handleFlower(m, -1)}>
                    -1
                  </button>
                  <button className="btn btn-ghost btn-danger" onClick={() => handleDelete(m)}>
                    删除
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
        <div className="reward-legend">🌸 = 1 朵 ｜ ⭐ = 10 朵 ｜ 👑 = 100 朵</div>
      </Card>

      <Card title="🎲 今天谁来？随机抽选">
        <div className="picker-display">
          {picked ? (
            <span className="picker-result">
              {picked.emoji}
              {picked.badge} {picked.name}
            </span>
          ) : (
            '点击按钮开始抽选~'
          )}
        </div>
        <div style={{ textAlign: 'center', marginTop: '1rem' }}>
          <button className="btn btn-primary" onClick={handlePick} disabled={picking || members.length === 0}>
            {picking ? '抽选中…' : '开始抽选！'}
          </button>
        </div>
      </Card>
    </div>
  );
}
