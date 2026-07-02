import { useEffect, useRef, useState } from 'react';
import { buyShop, getBusinessGame, resetBusinessGame } from '@/api/services';
import { Banner, Card, PageTitle } from '@/components/ui';
import type { BusinessState } from '@/api/types';

function fmt(n: number): string {
  return Math.floor(n).toLocaleString();
}

export function BusinessPage() {
  const [state, setState] = useState<BusinessState | null>(null);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  // 本地实时显示现金增长，避免频繁请求后端。
  const localMoney = useRef(0);
  const [displayMoney, setDisplayMoney] = useState(0);

  const load = async () => {
    try {
      const data = await getBusinessGame();
      setState(data);
      localMoney.current = data.money;
      setDisplayMoney(data.money);
      if (data.offline_earned && data.offline_earned > 0) {
        setInfo(`欢迎回来！离线期间赚了 ¥${fmt(data.offline_earned)}。`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  // 每秒按收益率本地累加现金显示。
  useEffect(() => {
    const timer = setInterval(() => {
      if (state) {
        localMoney.current += state.income_per_second;
        setDisplayMoney(localMoney.current);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [state]);

  const handleBuy = async (shopId: string) => {
    setError('');
    try {
      const data = await buyShop(shopId);
      setState(data);
      localMoney.current = data.money;
      setDisplayMoney(data.money);
    } catch (err) {
      setError(err instanceof Error ? err.message : '购买失败');
    }
  };

  const handleReset = async () => {
    if (!window.confirm('确定要重置游戏吗？所有进度会清空。')) return;
    const data = await resetBusinessGame();
    setState(data);
    localMoney.current = data.money;
    setDisplayMoney(data.money);
    setInfo('');
  };

  return (
    <div>
      <PageTitle title="🏪 小小企业家" subtitle="从小摊位起步，赚钱升级，成为大企业家！" />
      {error && <Banner kind="error" message={error} />}
      {info && <Banner kind="info" message={info} />}

      {state && (
        <Card
          title={`💰 现金 ¥${fmt(displayMoney)}`}
          actions={
            <button className="btn btn-ghost btn-danger" onClick={handleReset}>
              重置
            </button>
          }
        >
          <div className="stat-row" style={{ marginBottom: '1rem' }}>
            <div className="stat">
              <span className="stat-value">¥{fmt(state.total_earned)}</span>
              <span className="stat-label">累计赚取</span>
            </div>
            <div className="stat">
              <span className="stat-value">¥{fmt(state.income_per_second)}/秒</span>
              <span className="stat-label">每秒收益</span>
            </div>
          </div>

          <div className="shop-grid">
            {state.shops.map((shop) => {
              const owned = shop.level > 0;
              const affordable = displayMoney >= shop.next_cost;
              return (
                <div key={shop.id} className={`shop-card ${owned ? 'owned' : ''}`}>
                  <div className="shop-icon">{shop.icon}</div>
                  <div className="shop-name">{shop.name}</div>
                  <div className="shop-info">
                    {owned ? `${shop.level} 级 · ¥${fmt(shop.income)}/秒` : shop.desc}
                  </div>
                  <button
                    className={`btn ${owned ? 'btn-ghost' : 'btn-primary'}`}
                    disabled={!affordable}
                    onClick={() => handleBuy(shop.id)}
                  >
                    {owned ? '升级' : '购买'} ¥{fmt(shop.next_cost)}
                  </button>
                </div>
              );
            })}
          </div>
        </Card>
      )}
    </div>
  );
}
