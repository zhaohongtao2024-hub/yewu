import { Outlet, Navigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const handleLogout = () => {
    logout();
  };

  const isManager = user.roles.includes('manager');

  const isActive = (path) => location.pathname === path ? 'active' : '';

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1>FlowCollab</h1>
          <div className="user-info">
            {user.display_name} ({user.roles.join(', ')})
          </div>
        </div>
        
        <nav className="sidebar-nav">
          <div className="nav-section">
            <div className="nav-section-title">核心业务</div>
            <Link to="/" className={`nav-item ${isActive('/')}`}>
              <span className="icon">📊</span> 仪表盘
            </Link>
            <Link to="/orders" className={`nav-item ${isActive('/orders')}`}>
              <span className="icon">📄</span> 业务单
            </Link>
            <Link to="/customers" className={`nav-item ${isActive('/customers')}`}>
              <span className="icon">🏢</span> 客户管理
            </Link>
          </div>

          <div className="nav-section">
            <div className="nav-section-title">协同处理</div>
            <Link to="/escalations" className={`nav-item ${isActive('/escalations')}`}>
              <span className="icon">⚠️</span> 升级处理
            </Link>
            <Link to="/knowledge" className={`nav-item ${isActive('/knowledge')}`}>
              <span className="icon">📚</span> 知识库
            </Link>
          </div>

          {isManager && (
            <div className="nav-section">
              <div className="nav-section-title">系统配置</div>
              <Link to="/flow-config" className={`nav-item ${isActive('/flow-config')}`}>
                <span className="icon">⚙️</span> 流程配置
              </Link>
              <Link to="/users" className={`nav-item ${isActive('/users')}`}>
                <span className="icon">👥</span> 用户管理
              </Link>
            </div>
          )}
        </nav>

        <div className="sidebar-footer">
          <Link to="/mobile" className="btn btn-secondary" style={{ width: '100%', marginBottom: '8px', textAlign: 'center', display: 'block', textDecoration: 'none' }}>
            📱 移动端
          </Link>
          <button onClick={handleLogout} className="btn btn-secondary" style={{ width: '100%' }}>
            退出登录
          </button>
        </div>
      </aside>
      
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
