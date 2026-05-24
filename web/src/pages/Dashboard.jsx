import { useState, useEffect } from 'react';
import { api } from '../api';

export default function Dashboard() {
  const [stats, setStats] = useState({
    customers: 0,
    orders: 0,
    escalations: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [custRes, ordRes, escRes] = await Promise.all([
          api.getCustomers(),
          api.getOrders(),
          api.getEscalations().catch(() => []) // non-managers might fail this, that's fine for now
        ]);
        
        setStats({
          customers: custRes.length,
          orders: ordRes.length,
          escalations: escRes.length,
        });
      } catch (e) {
        console.error('Failed to load stats', e);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  if (loading) return <div className="loading"><div className="spinner"></div> 加载中...</div>;

  return (
    <>
      <header className="page-header">
        <h2>仪表盘</h2>
      </header>
      
      <div className="page-body">
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">🏢</div>
            <div className="stat-value">{stats.customers}</div>
            <div className="stat-label">总客户数</div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">📄</div>
            <div className="stat-value">{stats.orders}</div>
            <div className="stat-label">总业务单</div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">⚠️</div>
            <div className="stat-value">{stats.escalations}</div>
            <div className="stat-label">升级处理中</div>
          </div>
          <div className="stat-card" style={{ borderColor: 'var(--success)' }}>
            <div className="stat-icon">✅</div>
            <div className="stat-value">98%</div>
            <div className="stat-label">流程履约率</div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: '16px' }}>系统公告</h3>
          <p style={{ color: 'var(--text-secondary)' }}>欢迎使用 FlowCollab 流程协同管理系统。左侧导航栏可访问各个业务模块。</p>
        </div>
      </div>
    </>
  );
}
