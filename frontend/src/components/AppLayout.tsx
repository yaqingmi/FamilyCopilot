import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: '首页', icon: '🏠', end: true },
  { to: '/assistant', label: 'AI 助手', icon: '🤖' },
  { to: '/homework', label: '作业管理', icon: '📚' },
  { to: '/exams', label: '考试管理', icon: '📝' },
  { to: '/schedule', label: '时间安排', icon: '📅' },
  { to: '/family', label: '家庭协调', icon: '👨‍👩‍👧' },
  { to: '/rewards', label: '小红花榜', icon: '🌸' },
  { to: '/business', label: '小小企业家', icon: '🏪' },
  { to: '/outings', label: '出去玩', icon: '🎉' },
  { to: '/profile', label: '个人信息', icon: '👤' },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <button className="menu-toggle" onClick={() => setMenuOpen((v) => !v)} aria-label="切换菜单">
          ☰
        </button>
        <span className="brand">FamilyCopilot</span>
        <div className="header-right">
          <span className="user-chip">{user?.username}</span>
          <button className="btn btn-ghost" onClick={handleLogout}>
            退出登录
          </button>
        </div>
      </header>

      <div className="app-body">
        <nav className={`sidebar ${menuOpen ? 'open' : ''}`} onClick={() => setMenuOpen(false)}>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
