/**
 * MobileApp.jsx — 流程协同系统移动端主界面
 *
 * 功能：
 * - 5 大 Tab 页面（看板、客户、意向、待办、配置）
 * - 底部详情抽屉 (Bottom Sheet)，对接全套流程流转 API
 * - Light / Neon / Gold 三套风格动态切换
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';
import '../mobile.css';

// ── 状态映射 ──────────────────────────────────────────
const PRIMARY_LABEL = {
  intention: '意向阶段', processing: '办理阶段',
  escalated: '升级处理', completed: '已完成',
};
const SECONDARY_LABEL = {
  negotiating: '洽谈中', material_pending: '资料待提供',
  pending_contract: '待签约付款', project_started: '已立项',
  flow_executing: '流程执行中', pending_confirm: '待客户确认',
  escalation: '升级处理', process_done: '处理完成',
  ready_for_handover: '准备就绪',
};

const TAG_CLASS_MAP = {
  intention: 'm-tag-intention', processing: 'm-tag-handle',
  escalated: 'm-tag-danger', completed: 'm-tag-success',
};

// 进度百分比估算
function getProgress(order) {
  const map = {
    negotiating: 10, material_pending: 25, pending_contract: 40,
    project_started: 50, flow_executing: 65, pending_confirm: 80,
    escalation: 50, process_done: 90, ready_for_handover: 100,
  };
  return map[order.secondary_status] || 0;
}

// ── SVG 图标组件 ──────────────────────────────────────
function IconLayers() {
  return (<svg viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none"/></svg>);
}
function IconDashboard() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>);
}
function IconUsers() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>);
}
function IconFolder() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>);
}
function IconCheck() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>);
}
function IconSettings() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>);
}
function IconBell() {
  return (<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>);
}
function IconUser() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>);
}
function IconClock() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>);
}
function IconFile() {
  return (<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>);
}
function IconSearch() {
  return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>);
}
function IconPlus() {
  return (<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>);
}
function IconAlert() {
  return (<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.5"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>);
}


// ══════════════════════════════════════════════════════
//  主组件
// ══════════════════════════════════════════════════════
export default function MobileApp() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  // 登录守卫
  useEffect(() => {
    if (!user) navigate('/login', { replace: true });
  }, [user, navigate]);

  // ── 主题 ──
  const [theme, setTheme] = useState(() => localStorage.getItem('mobile-theme') || 'light');
  const handleThemeChange = (e) => {
    const v = e.target.value;
    setTheme(v);
    localStorage.setItem('mobile-theme', v);
  };

  // ── Tab ──
  const [activeTab, setActiveTab] = useState('dashboard');

  // ── 数据 ──
  const [orders, setOrders] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [bizTypes, setBizTypes] = useState([]);
  const [escalations, setEscalations] = useState([]);
  const [allUsers, setAllUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  // ── 过滤 ──
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchKeyword, setSearchKeyword] = useState('');

  // ── 底部抽屉 ──
  const [sheetOpen, setSheetOpen] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [orderDetail, setOrderDetail] = useState(null);
  const [flowInstance, setFlowInstance] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // ── 模态弹窗 ──
  const [modal, setModal] = useState(''); // '' | 'newOrder' | 'newCustomer' | 'material' | 'contract' | 'payment' | 'startFlow' | 'submitStep' | 'rollback' | 'escalate'
  const [form, setForm] = useState({});
  const [submitting, setSubmitting] = useState(false);

  // ── 模态弹窗附属数据 ──
  const [templates, setTemplates] = useState([]);
  const [executors, setExecutors] = useState([]);

  // ── Toast ──
  const [toast, setToast] = useState({ show: false, msg: '', type: 'success' });
  const showToast = (msg, type = 'success') => {
    setToast({ show: true, msg, type });
    setTimeout(() => setToast(t => ({ ...t, show: false })), 2000);
  };

  // ── 加载全局数据 ──
  const fetchAll = useCallback(async () => {
    setLoading(true);
    try {
      const [ordRes, custRes, btRes] = await Promise.all([
        api.getOrders(),
        api.getCustomers(),
        api.getBusinessTypes(),
      ]);
      setOrders(ordRes);
      setCustomers(custRes);
      setBizTypes(btRes);
      // 非 manager 可能无权限
      try { setEscalations(await api.getEscalations()); } catch { setEscalations([]); }
      try { setAllUsers(await api.getUsers()); } catch { setAllUsers([]); }
    } catch (e) {
      console.error('MobileApp fetchAll error:', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { if (user) fetchAll(); }, [user, fetchAll]);

  // ── 打开抽屉 ──
  const openSheet = async (order) => {
    setSelectedOrder(order);
    setSheetOpen(true);
    setDetailLoading(true);
    try {
      const detail = await api.getOrder(order.id);
      setOrderDetail(detail);
      try { setFlowInstance(await api.getFlowInstance(order.id)); } catch { setFlowInstance(null); }
    } catch (e) {
      showToast('加载详情失败: ' + e.message, 'error');
    } finally {
      setDetailLoading(false);
    }
  };

  const closeSheet = () => { setSheetOpen(false); setSelectedOrder(null); setOrderDetail(null); setFlowInstance(null); };

  // ── 打开表单弹窗 ──
  const openModal = async (type) => {
    setForm({});
    setModal(type);
    if (type === 'startFlow' && orderDetail) {
      try {
        const allBt = await api.getBusinessTypes();
        const bt = allBt.find(t => t.code === orderDetail.business_type);
        if (bt) setTemplates(await api.getFlowTemplates(bt.id));
        setExecutors(await api.getExecutors());
      } catch (e) { showToast(e.message, 'error'); }
    }
    if (type === 'newOrder') {
      try {
        const allBt = await api.getBusinessTypes();
        setBizTypes(allBt);
      } catch {}
    }
  };

  // ── 提交表单 ──
  const handleFormSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const oid = orderDetail?.id;
      switch (modal) {
        case 'newOrder': {
          const allBt = bizTypes;
          const selectedBt = allBt.find(b => b.code === form.business_type);
          const businessTypeIds = selectedBt ? [selectedBt.id] : [];
          await api.createOrder({
            title: form.title,
            customer_id: Number(form.customer_id),
            description: form.description || '',
            business_type_ids: businessTypeIds,
          });
          showToast('业务单创建成功');
          break;
        }
        case 'newCustomer':
          await api.createCustomer({
            name: form.name,
            phone: form.phone || '',
            company: form.company || '',
            contacts: [],
          });
          showToast('客户创建成功');
          break;
        case 'material':
          await api.addMaterial(oid, { material_name: form.name, material_type: 'send', description: form.desc || '' });
          await api.updateCaseStatus(oid, { action: '发送资料' });
          showToast('资料已添加，进入下一环节');
          break;
        case 'contract':
          await api.createOrUpdateContract(oid, {
            contract_no: form.contract_no || '',
            contract_amount: parseFloat(form.amount) || undefined,
            paid_amount: parseFloat(form.paid) || undefined,
            payment_method: form.method || '',
          });
          await api.updateCaseStatus(oid, { action: '更新跟进结果' });
          showToast('合同信息已保存，进入下一环节');
          break;
        case 'payment':
          await api.updateCaseStatus(oid, { action: '确认签约付款完成' });
          showToast('付款已确认，已转入办理阶段');
          break;
        case 'startFlow':
          await api.startFlow(oid, {
            template_id: parseInt(form.template_id),
            executor_id: parseInt(form.executor_id),
          });
          showToast('流程已启动');
          break;
        case 'submitStep':
          await api.submitStep(oid, form.result || '');
          showToast('步骤已提交');
          break;
        case 'rollback':
          await api.rollbackStep(oid, form.reason || '');
          showToast('已退回上一步');
          break;
        case 'escalate':
          await api.escalateOrder(oid, form.reason);
          showToast('已升级处理');
          break;
        case 'confirmHandover':
          await api.updateCaseStatus(oid, { action: '确认移交' });
          showToast('确认移交成功');
          break;
        case 'customerConfirm':
          await api.customerConfirm(oid);
          showToast('客户确认完成');
          break;
        case 'newUser': {
          const isCust = (form.roles || []).includes('customer');
          await api.createUser({
            username: isCust ? form.company_name : form.username,
            password: isCust ? form.tax_number : form.password,
            display_name: form.display_name,
            phone: form.phone || null,
            roles: form.roles || ['salesperson'],
            company_name: isCust ? form.company_name : undefined,
            tax_number: isCust ? form.tax_number : undefined,
          });
          showToast('用户创建成功');
          break;
        }
        case 'editUserRoles':
          await api.assignRoles(form.edit_user_id, form.roles);
          showToast('角色已更新');
          break;
        default: break;
      }
      setModal('');
      // 刷新数据
      await fetchAll();
      if (oid) {
        // 重新加载抽屉中的详情
        try {
          const d = await api.getOrder(oid);
          setOrderDetail(d);
          try { setFlowInstance(await api.getFlowInstance(oid)); } catch { setFlowInstance(null); }
        } catch { closeSheet(); }
      }
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  if (!user) return null;

  // ── 过滤业务单 ──
  const filteredOrders = orders.filter(o => {
    if (statusFilter !== 'all' && o.primary_status !== statusFilter) return false;
    return true;
  });

  // 统计
  const stats = {
    intention: orders.filter(o => o.primary_status === 'intention').length,
    processing: orders.filter(o => o.primary_status === 'processing').length,
    escalated: orders.filter(o => o.primary_status === 'escalated').length,
    completed: orders.filter(o => o.primary_status === 'completed').length,
  };
  const completionRate = orders.length > 0 ? Math.round((stats.completed / orders.length) * 100) : 0;

  // 意向阶段业务单
  const intentionOrders = orders.filter(o => o.primary_status === 'intention');

  // 待办：办理中的业务单（当前用户相关）
  const todoOrders = orders.filter(o =>
    o.primary_status === 'processing' || o.primary_status === 'escalated'
  );

  // 客户搜索
  const filteredCustomers = customers.filter(c => {
    if (!searchKeyword) return true;
    const kw = searchKeyword.toLowerCase();
    return (c.name || '').toLowerCase().includes(kw) ||
           (c.phone || '').toLowerCase().includes(kw) ||
           (c.company || '').toLowerCase().includes(kw);
  });

  // 业务类型数据
  const categories = bizTypes.filter(b => b.parent_id === null);

  // 用户名缩写
  const initials = user?.display_name ? user.display_name.slice(0, 2) : 'U';

  // ── 角色互斥逻辑（用于移动端用户管理）──
  const ROLE_LABELS_M = { customer: '客户', salesperson: '业务员', executor: '执行人', manager: '管理者' };
  const toggleRoleMobile = (roles, role) => {
    if (role === 'customer') {
      return roles.includes('customer') ? [] : ['customer'];
    } else {
      let newRoles = roles.filter(r => r !== 'customer');
      if (newRoles.includes(role)) {
        newRoles = newRoles.filter(r => r !== role);
      } else {
        newRoles.push(role);
      }
      return newRoles;
    }
  };

  // ── Tab 页面配置 ──
  const tabConfig = {
    dashboard: { title: '工作看板', subtitle: '以下是您当前需要关注的业务进度概览。' },
    customers: { title: '客户档案', subtitle: '维护客户的系统账号关联、企业基本档案及历史轨迹。' },
    intentions: { title: '意向跟进', subtitle: '查看和推进洽谈中、待提供资料、待签约付款的业务。' },
    tasks: { title: '待办任务', subtitle: '办理阶段的待办任务池，专注于推动步骤提交。' },
    settings: { title: '系统管理', subtitle: '用户管理与流程配置。' },
  };

  // ══════════════════════════════════════════════════════
  //  渲染
  // ══════════════════════════════════════════════════════
  return (
    <div className={`mobile-root theme-${theme}`}>
      <div className="mobile-page-wrapper">
        <div className="m-phone-frame">
          {/* 刘海 */}
          <div className="m-phone-notch"></div>

          {/* 状态栏 */}
          <div className="m-status-bar">
            <span>{new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</span>
            <div style={{ display: 'flex', gap: '4px' }}>
              <span>5G</span>
              <span>📶</span>
              <span>🔋 85%</span>
            </div>
          </div>

          {/* 顶部导航 */}
          <header className="m-header">
            <div className="m-logo-area">
              <div className="m-logo-icon"><IconLayers /></div>
              <span className="m-logo-text">NexFlow</span>
            </div>
            <div className="m-style-picker">
              <select value={theme} onChange={handleThemeChange}>
                <option value="light">🎨 浅色商务</option>
                <option value="neon">🎨 深色霓虹</option>
                <option value="gold">🎨 深色暖金</option>
              </select>
            </div>
            <div className="m-header-actions">
              <div className="m-notification-bell">
                <IconBell />
                {stats.escalated > 0 && <div className="m-notification-dot"></div>}
              </div>
              <div className="m-avatar" onClick={logout} title="退出登录">{initials}</div>
            </div>
          </header>

          {/* 主内容区 */}
          <main className="m-content">
            {/* 欢迎区 */}
            <section className="m-welcome">
              <h1>{tabConfig[activeTab]?.title}</h1>
              <p>{tabConfig[activeTab]?.subtitle}</p>
            </section>

            {loading ? (
              <div className="m-loading"><div className="m-spinner"></div>加载中...</div>
            ) : (
              <>
                {/* ── Tab: 工作看板 ── */}
                {activeTab === 'dashboard' && (
                  <>
                    {/* 统计卡片 */}
                    <section className="m-stats-carousel">
                      <div className="m-stat-card">
                        <span className="m-stat-header">意向跟进中</span>
                        <span className="m-stat-value">{stats.intention} 件</span>
                      </div>
                      <div className="m-stat-card success">
                        <span className="m-stat-header">办理执行中</span>
                        <span className="m-stat-value">{stats.processing} 件</span>
                      </div>
                      <div className="m-stat-card danger">
                        <span className="m-stat-header">升级待处理</span>
                        <span className="m-stat-value" style={{ color: 'var(--danger)' }}>{stats.escalated} 件</span>
                      </div>
                      <div className="m-stat-card warning">
                        <span className="m-stat-header">完成率</span>
                        <span className="m-stat-value">{completionRate}%</span>
                      </div>
                    </section>

                    {/* 筛选 + 列表 */}
                    <section className="m-section-header">
                      <div className="m-section-title">
                        <IconFile /> 协同项目
                        <span style={{ marginLeft: 'auto', fontSize: 11, fontWeight: 500, color: 'var(--text-muted)', cursor: 'pointer' }} onClick={() => openModal('newOrder')}>
                          <IconPlus /> 登记立项
                        </span>
                      </div>
                      <div className="m-filter-tabs">
                        {[
                          { key: 'all', label: '全部' },
                          { key: 'intention', label: '意向' },
                          { key: 'processing', label: '办理中' },
                          { key: 'escalated', label: '升级中' },
                          { key: 'completed', label: '已完成' },
                        ].map(f => (
                          <button key={f.key} className={`m-filter-btn ${statusFilter === f.key ? 'active' : ''}`}
                            onClick={() => setStatusFilter(f.key)}>
                            {f.label}
                          </button>
                        ))}
                      </div>
                    </section>

                    <section className="m-case-list">
                      {filteredOrders.length === 0 ? (
                        <div className="m-empty"><div className="icon">📄</div>暂无业务单</div>
                      ) : filteredOrders.map(o => (
                        <div key={o.id}
                          className={`m-case-card ${o.primary_status === 'escalated' ? 'escalated' : ''}`}
                          onClick={() => openSheet(o)}>
                          <div className="m-case-top">
                            <div>
                              <span className="m-case-no">{o.order_no}</span>
                              <h3 className="m-case-title">{o.customer_name}<br />{o.title}</h3>
                            </div>
                            <span className={`m-tag ${TAG_CLASS_MAP[o.primary_status] || ''}`}>
                              {PRIMARY_LABEL[o.primary_status] || o.primary_status}
                            </span>
                          </div>
                          <div className="m-case-meta">
                            <div className="m-case-meta-item"><IconUser /><span>{o.salesperson_name || '-'}</span></div>
                            <div className="m-case-meta-item"><IconClock /><span>{SECONDARY_LABEL[o.secondary_status] || o.secondary_status}</span></div>
                          </div>
                          <div className="m-progress-bar">
                            <div className="m-progress-fill" style={{
                              width: `${getProgress(o)}%`,
                              background: o.primary_status === 'escalated' ? 'var(--danger-gradient)' : undefined,
                            }}></div>
                          </div>
                        </div>
                      ))}
                    </section>
                  </>
                )}

                {/* ── Tab: 客户管理 ── */}
                {activeTab === 'customers' && (
                  <>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <div className="m-search-bar" style={{ flex: 1 }}>
                        <IconSearch />
                        <input placeholder="搜索客户名称、电话、公司…"
                          value={searchKeyword} onChange={e => setSearchKeyword(e.target.value)} />
                      </div>
                      <button className="m-btn m-btn-primary" style={{ flex: 'none', padding: '8px 12px', borderRadius: 'var(--radius-md)' }}
                        onClick={() => openModal('newCustomer')}>
                        <IconPlus />
                      </button>
                    </div>

                    <section className="m-case-list">
                      {filteredCustomers.length === 0 ? (
                        <div className="m-empty"><div className="icon">🏢</div>暂无客户数据</div>
                      ) : filteredCustomers.map(c => (
                        <div key={c.id} className="m-customer-card">
                          <div className="m-customer-name">{c.name}</div>
                          <div className="m-customer-info">
                            {c.phone && <span>📞 {c.phone}</span>}
                            {c.company && <span>🏢 {c.company}</span>}
                            <span>👤 {c.salesperson_name || '-'}</span>
                          </div>
                        </div>
                      ))}
                    </section>
                  </>
                )}

                {/* ── Tab: 意向跟进 ── */}
                {activeTab === 'intentions' && (
                  <section className="m-case-list">
                    {intentionOrders.length === 0 ? (
                      <div className="m-empty"><div className="icon">📂</div>暂无意向阶段业务</div>
                    ) : intentionOrders.map(o => (
                      <div key={o.id} className="m-case-card" onClick={() => openSheet(o)}>
                        <div className="m-case-top">
                          <div>
                            <span className="m-case-no">{o.order_no}</span>
                            <h3 className="m-case-title">{o.customer_name}<br />{o.title}</h3>
                          </div>
                          <span className={`m-tag m-tag-intention`}>
                            {SECONDARY_LABEL[o.secondary_status] || '意向'}
                          </span>
                        </div>
                        <div className="m-case-meta">
                          <div className="m-case-meta-item"><IconUser /><span>{o.salesperson_name || '-'}</span></div>
                          <div className="m-case-meta-item"><IconClock /><span>{new Date(o.created_at).toLocaleDateString()}</span></div>
                        </div>
                        <div className="m-progress-bar">
                          <div className="m-progress-fill" style={{ width: `${getProgress(o)}%` }}></div>
                        </div>
                      </div>
                    ))}
                  </section>
                )}

                {/* ── Tab: 待办任务 ── */}
                {activeTab === 'tasks' && (
                  <section className="m-case-list">
                    {todoOrders.length === 0 ? (
                      <div className="m-empty"><div className="icon">✅</div>暂无待办任务</div>
                    ) : todoOrders.map(o => (
                      <div key={o.id} className={`m-case-card ${o.primary_status === 'escalated' ? 'escalated' : ''}`}
                        onClick={() => openSheet(o)}>
                        <div className="m-case-top">
                          <div>
                            <span className="m-case-no">{o.order_no}</span>
                            <h3 className="m-case-title">{o.customer_name}<br />{o.title}</h3>
                          </div>
                          <span className={`m-tag ${TAG_CLASS_MAP[o.primary_status] || ''}`}>
                            {SECONDARY_LABEL[o.secondary_status] || o.secondary_status}
                          </span>
                        </div>
                        <div className="m-case-meta">
                          <div className="m-case-meta-item"><IconUser /><span>{o.salesperson_name || '-'}</span></div>
                        </div>
                      </div>
                    ))}
                  </section>
                )}

                {/* ── Tab: 系统管理（用户管理 + 流程配置） ── */}
                {activeTab === 'settings' && (
                  <>
                    {/* 用户管理区域 */}
                    <section className="m-section-header">
                      <div className="m-section-title">
                        <IconUser /> 用户管理
                        <span style={{ marginLeft: 'auto', fontSize: 11, fontWeight: 500, color: 'var(--text-muted)', cursor: 'pointer' }}
                          onClick={() => { setForm({ roles: ['salesperson'] }); setModal('newUser'); }}>
                          <IconPlus /> 新建用户
                        </span>
                      </div>
                    </section>

                    <section className="m-case-list">
                      {allUsers.length === 0 ? (
                        <div className="m-empty"><div className="icon">👥</div>暂无用户数据</div>
                      ) : allUsers.map(u => (
                        <div key={u.id} className="m-customer-card" onClick={() => {
                          setForm({ edit_user_id: u.id, roles: [...u.roles] });
                          setModal('editUserRoles');
                        }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div className="m-customer-name">{u.display_name}</div>
                            <span style={{ fontSize: 10, color: u.is_active ? 'var(--success)' : 'var(--text-muted)', fontWeight: 600 }}>
                              {u.is_active ? '● 启用' : '○ 禁用'}
                            </span>
                          </div>
                          <div className="m-customer-info">
                            <span>🔑 {u.username}</span>
                            {u.phone && <span>📞 {u.phone}</span>}
                          </div>
                          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginTop: 2 }}>
                            {u.roles.map(r => {
                              const colors = { customer: '#d97706', salesperson: '#2563eb', executor: '#16a34a', manager: '#dc2626' };
                              const bgs = { customer: 'rgba(217,119,6,0.1)', salesperson: 'rgba(37,99,235,0.1)', executor: 'rgba(22,163,74,0.1)', manager: 'rgba(220,38,38,0.1)' };
                              return (
                                <span key={r} style={{ fontSize: 9, fontWeight: 700, padding: '2px 6px', borderRadius: 6, background: bgs[r], color: colors[r] }}>
                                  {ROLE_LABELS_M[r] || r}
                                </span>
                              );
                            })}
                          </div>
                        </div>
                      ))}
                    </section>

                    {/* 流程配置区域 */}
                    <section className="m-section-header" style={{ marginTop: 8 }}>
                      <div className="m-section-title"><IconSettings /> 流程配置</div>
                    </section>

                    <section className="m-case-list">
                      {categories.length === 0 ? (
                        <div className="m-empty"><div className="icon">⚙️</div>暂无业务类型配置</div>
                      ) : categories.map(cat => {
                        const subs = bizTypes.filter(b => b.parent_id === cat.id);
                        return (
                          <div key={cat.id} className="m-config-card">
                            <div className="m-config-title">
                              {cat.name}
                              <span className="m-config-badge">{subs.length} 子类</span>
                            </div>
                            {subs.map(sub => (
                              <div key={sub.id} style={{ paddingLeft: 8, borderLeft: '2px solid var(--border-color)', marginTop: 4 }}>
                                <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 4 }}>{sub.name}</div>
                                <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>代码: {sub.code}</div>
                              </div>
                            ))}
                          </div>
                        );
                      })}
                    </section>
                  </>
                )}
              </>
            )}
          </main>

          {/* ── 底部抽屉遮罩 ── */}
          <div className={`m-sheet-overlay ${sheetOpen ? 'open' : ''}`} onClick={closeSheet}></div>

          {/* ── 底部抽屉 ── */}
          <div className={`m-bottom-sheet ${sheetOpen ? 'open' : ''}`}>
            <div className="m-sheet-handle-bar" onClick={closeSheet}>
              <div className="m-sheet-handle"></div>
            </div>
            <div className="m-sheet-content">
              {detailLoading ? (
                <div className="m-loading"><div className="m-spinner"></div>加载详情...</div>
              ) : orderDetail && (
                <>
                  {/* 抽屉头部 */}
                  <div className="m-sheet-header">
                    <div>
                      <span className={`m-tag ${TAG_CLASS_MAP[orderDetail.primary_status] || ''}`} style={{ marginBottom: 6, display: 'inline-block' }}>
                        {PRIMARY_LABEL[orderDetail.primary_status]}
                      </span>
                      <h2 style={{ fontFamily: 'var(--font-title)', fontSize: 16, fontWeight: 700, color: 'var(--text-primary)' }}>
                        {orderDetail.customer_name || '未知客户'}
                      </h2>
                      <p style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2 }}>
                        {orderDetail.title} | {orderDetail.order_no}
                      </p>
                    </div>
                  </div>

                  {/* 升级警告 */}
                  {orderDetail.primary_status === 'escalated' && (
                    <div className="m-escalation-badge">
                      <div className="m-escalation-title"><IconAlert /> 升级处理中</div>
                      <div style={{ marginTop: 4 }}>此业务单已被标记为异常，等待管理者协调解决。</div>
                    </div>
                  )}

                  {/* 基本信息 */}
                  <div className="m-info-card">
                    <div><b>当前状态：</b>{SECONDARY_LABEL[orderDetail.secondary_status] || orderDetail.secondary_status}</div>
                    <div><b>业务员：</b>{orderDetail.salesperson_name || '-'}</div>
                    <div><b>执行人：</b>{orderDetail.executor_name || '未分配'}</div>
                    {orderDetail.contract_amount != null && <div><b>合同金额：</b>¥{orderDetail.contract_amount?.toLocaleString()}</div>}
                    {orderDetail.paid_amount != null && orderDetail.paid_amount > 0 && <div><b>已付金额：</b>¥{orderDetail.paid_amount?.toLocaleString()}</div>}
                  </div>

                  {/* 流程步骤条 */}
                  {flowInstance && flowInstance.step_records && (
                    <div>
                      <h4 style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 10 }}>
                        流程协同链路 (步骤 {flowInstance.current_step}/{flowInstance.total_steps})
                      </h4>
                      <div className="m-step-tracker">
                        {flowInstance.step_records.map((step, i) => {
                          let cls = '';
                          if (step.status === 'completed') cls = 'completed';
                          else if (step.status === 'in_progress') cls = 'active';
                          return (
                            <div key={step.id || i} className={`m-step-item ${cls}`}>
                              <div className="m-step-indicator">
                                {step.status === 'completed' ? '✓' : step.step_order}
                              </div>
                              <div className="m-step-title">
                                第{step.step_order}步：{step.step_name}
                                {step.status === 'rolled_back' && ' (已退回)'}
                              </div>
                              {step.result && <div className="m-step-desc">{step.result}</div>}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* 操作按钮区域 */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {/* 意向阶段操作 */}
                    {orderDetail.primary_status === 'intention' && (
                      <>
                        {orderDetail.secondary_status === 'negotiating' && (
                          <button className="m-btn m-btn-primary" onClick={() => openModal('material')}>📎 添加资料</button>
                        )}
                        {orderDetail.secondary_status === 'material_pending' && (
                          <button className="m-btn m-btn-primary" onClick={() => openModal('contract')}>📝 登记合同</button>
                        )}
                        {orderDetail.secondary_status === 'pending_contract' && (
                          <button className="m-btn m-btn-primary" onClick={() => openModal('payment')}>💰 确认签约付款</button>
                        )}
                      </>
                    )}

                    {/* 办理阶段操作 */}
                    {orderDetail.primary_status === 'processing' && (
                      <>
                        {orderDetail.secondary_status === 'project_started' && (
                          <button className="m-btn m-btn-primary" onClick={() => openModal('startFlow')}>🚀 启动协同流程</button>
                        )}
                        {orderDetail.secondary_status === 'flow_executing' && flowInstance && (
                          <>
                            <button className="m-btn m-btn-primary" onClick={() => openModal('submitStep')}>✅ 提交当前步骤</button>
                            {flowInstance.current_step > 1 && (
                              <button className="m-btn" onClick={() => openModal('rollback')}>↩️ 退回上一步</button>
                            )}
                            <button className="m-btn m-btn-danger" onClick={() => openModal('escalate')}>⚠️ 异常升级</button>
                          </>
                        )}
                        {orderDetail.secondary_status === 'pending_confirm' && (
                          <button className="m-btn m-btn-success" onClick={() => { setModal('customerConfirm'); }}>👤 客户确认通过</button>
                        )}
                      </>
                    )}

                    {/* 完成阶段操作 */}
                    {orderDetail.primary_status === 'completed' && orderDetail.secondary_status === 'process_done' && (
                      <button className="m-btn m-btn-success" onClick={() => { setModal('confirmHandover'); }}>🤝 确认移交</button>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>

          {/* ── 模态弹窗 ── */}
          {modal && (
            <div className="m-modal-overlay" onMouseDown={() => setModal('')}>
              <div className="m-modal" onMouseDown={e => e.stopPropagation()}>
                <form onSubmit={handleFormSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {/* 新建业务单 */}
                  {modal === 'newOrder' && (
                    <>
                      <h3>登记新需求</h3>
                      <div className="m-form-group">
                        <label>业务标题 *</label>
                        <input className="m-form-input" required placeholder="如：法人变更-xx科技"
                          value={form.title || ''} onChange={e => setForm({ ...form, title: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>关联客户 *</label>
                        <select className="m-form-select" required
                          value={form.customer_id || ''} onChange={e => setForm({ ...form, customer_id: e.target.value })}>
                          <option value="" disabled>请选择客户</option>
                          {customers.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                        </select>
                      </div>
                      <div className="m-form-group">
                        <label>业务类型</label>
                        <select className="m-form-select"
                          value={form.business_type || ''} onChange={e => setForm({ ...form, business_type: e.target.value })}>
                          <option value="">默认</option>
                          {bizTypes.filter(b => b.parent_id !== null).map(b => <option key={b.code} value={b.code}>{b.name}</option>)}
                        </select>
                      </div>
                      <div className="m-form-group">
                        <label>需求说明</label>
                        <textarea className="m-form-textarea" placeholder="简述客户需求..."
                          value={form.description || ''} onChange={e => setForm({ ...form, description: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 新建客户 */}
                  {modal === 'newCustomer' && (
                    <>
                      <h3>新增客户</h3>
                      <div className="m-form-group">
                        <label>客户名称 *</label>
                        <input className="m-form-input" required placeholder="公司或个人名称"
                          value={form.name || ''} onChange={e => setForm({ ...form, name: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>联系电话</label>
                        <input className="m-form-input" placeholder="手机号"
                          value={form.phone || ''} onChange={e => setForm({ ...form, phone: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>公司名称</label>
                        <input className="m-form-input" placeholder="所属企业"
                          value={form.company || ''} onChange={e => setForm({ ...form, company: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 添加资料 */}
                  {modal === 'material' && (
                    <>
                      <h3>添加资料</h3>
                      <div className="m-form-group">
                        <label>资料名称 *</label>
                        <input className="m-form-input" required placeholder="如：营业执照扫描件"
                          value={form.name || ''} onChange={e => setForm({ ...form, name: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>备注说明</label>
                        <textarea className="m-form-textarea" placeholder="补充信息..."
                          value={form.desc || ''} onChange={e => setForm({ ...form, desc: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 登记合同 */}
                  {modal === 'contract' && (
                    <>
                      <h3>登记/拟定合同</h3>
                      <div className="m-form-group">
                        <label>合同编号</label>
                        <input className="m-form-input" placeholder="HT-2026-XXX"
                          value={form.contract_no || ''} onChange={e => setForm({ ...form, contract_no: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>合同金额 (元)</label>
                        <input className="m-form-input" type="number" placeholder="0.00"
                          value={form.amount || ''} onChange={e => setForm({ ...form, amount: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>付款方式</label>
                        <input className="m-form-input" placeholder="如：转账、对公打款"
                          value={form.method || ''} onChange={e => setForm({ ...form, method: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 确认付款 */}
                  {modal === 'payment' && (
                    <>
                      <h3>确认签约付款</h3>
                      <div className="m-form-group">
                        <label>合同金额 (元)</label>
                        <input className="m-form-input" type="number" placeholder="0.00"
                          value={form.amount || ''} onChange={e => setForm({ ...form, amount: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>已付金额 (元)</label>
                        <input className="m-form-input" type="number" placeholder="0.00"
                          value={form.paid || ''} onChange={e => setForm({ ...form, paid: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 启动流程 */}
                  {modal === 'startFlow' && (
                    <>
                      <h3>启动协同流程</h3>
                      <div className="m-form-group">
                        <label>选择流程模板 *</label>
                        <select className="m-form-select" required
                          value={form.template_id || ''} onChange={e => setForm({ ...form, template_id: e.target.value })}>
                          <option value="" disabled>请选择模板</option>
                          {templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
                        </select>
                      </div>
                      <div className="m-form-group">
                        <label>指派执行人 *</label>
                        <select className="m-form-select" required
                          value={form.executor_id || ''} onChange={e => setForm({ ...form, executor_id: e.target.value })}>
                          <option value="" disabled>请选择执行人</option>
                          {executors.map(u => <option key={u.id} value={u.id}>{u.display_name}</option>)}
                        </select>
                      </div>
                    </>
                  )}

                  {/* 提交步骤 */}
                  {modal === 'submitStep' && (
                    <>
                      <h3>提交当前步骤</h3>
                      <div className="m-form-group">
                        <label>处理结果/备注</label>
                        <textarea className="m-form-textarea" placeholder="填写本步骤的处理结果..."
                          value={form.result || ''} onChange={e => setForm({ ...form, result: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 退回步骤 */}
                  {modal === 'rollback' && (
                    <>
                      <h3>退回上一步</h3>
                      <div className="m-form-group">
                        <label>退回原因 *</label>
                        <textarea className="m-form-textarea" required placeholder="说明退回原因..."
                          value={form.reason || ''} onChange={e => setForm({ ...form, reason: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 升级处理 */}
                  {modal === 'escalate' && (
                    <>
                      <h3>异常升级</h3>
                      <div className="m-form-group">
                        <label>升级原因 *</label>
                        <textarea className="m-form-textarea" required placeholder="描述异常情况…"
                          value={form.reason || ''} onChange={e => setForm({ ...form, reason: e.target.value })} />
                      </div>
                    </>
                  )}

                  {/* 客户确认 */}
                  {modal === 'customerConfirm' && (
                    <>
                      <h3>客户确认</h3>
                      <p style={{ fontSize: 12, color: 'var(--text-secondary)' }}>确认后将推进到下一步骤或完成流程。</p>
                    </>
                  )}

                  {/* 确认移交 */}
                  {modal === 'confirmHandover' && (
                    <>
                      <h3>确认移交</h3>
                      <p style={{ fontSize: 12, color: 'var(--text-secondary)' }}>确认实际工作已准备就绪并完成移交。</p>
                    </>
                  )}

                  {/* 新建用户 */}
                  {modal === 'newUser' && (
                    <>
                      <h3>新建用户</h3>
                      {/* 角色分配放最前 */}
                      <div className="m-form-group">
                        <label>角色分配 *</label>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 6 }}>
                          💡 选「客户」时表单切换为公司信息录入
                        </div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                          {['customer', 'salesperson', 'executor', 'manager'].map(role => {
                            const checked = (form.roles || []).includes(role);
                            const isCustomerSel = (form.roles || []).includes('customer');
                            const disabled = role !== 'customer' && isCustomerSel;
                            return (
                              <label key={role} style={{ display: 'flex', alignItems: 'center', gap: 4, opacity: disabled ? 0.35 : 1, cursor: disabled ? 'not-allowed' : 'pointer' }}>
                                <input type="checkbox" checked={checked} disabled={disabled}
                                  onChange={() => setForm({ ...form, roles: toggleRoleMobile(form.roles || [], role) })} />
                                <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-primary)' }}>
                                  {ROLE_LABELS_M[role]}
                                </span>
                              </label>
                            );
                          })}
                        </div>
                      </div>

                      <div className="m-form-group">
                        <label>姓名 *</label>
                        <input className="m-form-input" required placeholder="真实姓名"
                          value={form.display_name || ''} onChange={e => setForm({ ...form, display_name: e.target.value })} />
                      </div>
                      <div className="m-form-group">
                        <label>电话号码</label>
                        <input className="m-form-input" placeholder="手机号"
                          value={form.phone || ''} onChange={e => setForm({ ...form, phone: e.target.value })} />
                      </div>

                      {/* 客户角色：显示公司名称 + 税号 */}
                      {(form.roles || []).includes('customer') ? (
                        <>
                          <div className="m-form-group">
                            <label>🏢 公司名称 *</label>
                            <input className="m-form-input" required placeholder="企业全称"
                              value={form.company_name || ''} onChange={e => setForm({ ...form, company_name: e.target.value })} />
                          </div>
                          <div className="m-form-group">
                            <label>📋 公司税号 *</label>
                            <input className="m-form-input" required placeholder="统一社会信用代码"
                              value={form.tax_number || ''} onChange={e => setForm({ ...form, tax_number: e.target.value })} />
                          </div>
                          <div style={{ padding: '6px 10px', borderRadius: 6, background: 'rgba(217,119,6,0.1)', fontSize: 9, color: '#92400e' }}>
                            💡 客户账号以「公司名称」登录，「税号」为初始密码，同时自动创建客户档案。
                          </div>
                        </>
                      ) : (
                        /* 内部用户：显示用户名 + 密码 */
                        <>
                          <div className="m-form-group">
                            <label>用户名 *</label>
                            <input className="m-form-input" required placeholder="登录账号"
                              value={form.username || ''} onChange={e => setForm({ ...form, username: e.target.value })} />
                          </div>
                          <div className="m-form-group">
                            <label>密码 *</label>
                            <input className="m-form-input" required type="password" placeholder="至少6位"
                              value={form.password || ''} onChange={e => setForm({ ...form, password: e.target.value })} />
                          </div>
                        </>
                      )}
                    </>
                  )}

                  {/* 编辑用户角色 */}
                  {modal === 'editUserRoles' && (
                    <>
                      <h3>编辑角色</h3>
                      <div className="m-form-group">
                        <label>角色分配</label>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 6 }}>
                          💡 选「客户」时不可选其他角色
                        </div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                          {['customer', 'salesperson', 'executor', 'manager'].map(role => {
                            const checked = (form.roles || []).includes(role);
                            const isCustomerSel = (form.roles || []).includes('customer');
                            const disabled = role !== 'customer' && isCustomerSel;
                            return (
                              <label key={role} style={{ display: 'flex', alignItems: 'center', gap: 4, opacity: disabled ? 0.35 : 1, cursor: disabled ? 'not-allowed' : 'pointer' }}>
                                <input type="checkbox" checked={checked} disabled={disabled}
                                  onChange={() => setForm({ ...form, roles: toggleRoleMobile(form.roles || [], role) })} />
                                <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-primary)' }}>
                                  {ROLE_LABELS_M[role]}
                                </span>
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    </>
                  )}

                  <div className="m-modal-actions">
                    <button type="button" className="m-btn" onClick={() => setModal('')}>取消</button>
                    <button type="submit" className="m-btn m-btn-primary" disabled={submitting}>
                      {submitting ? '提交中...' : '确认'}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* ── Toast ── */}
          <div className={`m-toast ${toast.type} ${toast.show ? 'show' : ''}`}>{toast.msg}</div>

          {/* ── 底部导航栏 ── */}
          <nav className="m-navbar">
            {[
              { key: 'dashboard', label: '看板', Icon: IconDashboard },
              { key: 'customers', label: '客户', Icon: IconUsers },
              { key: 'intentions', label: '意向', Icon: IconFolder },
              { key: 'tasks', label: '待办', Icon: IconCheck },
              { key: 'settings', label: '管理', Icon: IconSettings },
            ].map(tab => (
              <button key={tab.key}
                className={`m-nav-item ${activeTab === tab.key ? 'active' : ''}`}
                onClick={() => { setActiveTab(tab.key); setStatusFilter('all'); setSearchKeyword(''); }}>
                <tab.Icon />
                <span>{tab.label}</span>
              </button>
            ))}
          </nav>
        </div>
      </div>
    </div>
  );
}
