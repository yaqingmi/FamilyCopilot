import { Link } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';
import { PageTitle } from '@/components/ui';

const FEATURES = [
  { to: '/assistant', label: 'AI 助手', icon: '🤖', desc: '获取学习帮助和计划建议。' },
  { to: '/homework', label: '作业管理', icon: '📚', desc: '跟踪并完成你的任务。' },
  { to: '/exams', label: '考试管理', icon: '📝', desc: '规划考试并查看成绩趋势。' },
  { to: '/schedule', label: '时间安排', icon: '📅', desc: '安排学习时间块和活动。' },
  { to: '/family', label: '家庭协调', icon: '👨‍👩‍👧', desc: '与家人协作管理任务。' },
  { to: '/rewards', label: '小红花榜', icon: '🌸', desc: '记录表现，奖励小红花。' },
  { to: '/business', label: '小小企业家', icon: '🏪', desc: '经营商铺，成为大企业家。' },
  { to: '/outings', label: '出去玩', icon: '🎉', desc: '随机推荐有趣的活动。' },
  { to: '/profile', label: '个人信息', icon: '👤', desc: '更新你的个人资料。' },
];

export function DashboardPage() {
  const { user } = useAuth();
  return (
    <div>
      <PageTitle title={`你好，${user?.username} 👋`} subtitle="今天想做点什么呢？" />
      <div className="feature-grid">
        {FEATURES.map((f) => (
          <Link key={f.to} to={f.to} className="feature-card">
            <span className="feature-icon">{f.icon}</span>
            <h3>{f.label}</h3>
            <p>{f.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
