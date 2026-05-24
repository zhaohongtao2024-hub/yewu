import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

// ── 状态中文映射 ──────────────────────────────────────
const STATUS_LABEL = {
  negotiating: '洽谈中',
  material_pending: '资料待提供',
  pending_contract: '待签约付款',
  project_started: '已立项',
  flow_executing: '流程执行中',
  pending_confirm: '待客户确认',
  escalation: '升级处理中',
  process_done: '处理完成',
  ready_for_handover: '实际工作准备就绪',
};

const PRIMARY_LABEL = {
  intention: '意向阶段',
  processing: '办理阶段',
  escalated: '升级处理',
  completed: '已完成',
};

// 主干流转顺序（用于渲染进度条）
const MAIN_STEPS = [
  { key: 'negotiating', label: '洽谈中', phase: '意向阶段' },
  { key: 'material_pending', label: '资料待提供', phase: '意向阶段' },
  { key: 'pending_contract', label: '待签约付款', phase: '意向阶段' },
  { key: 'project_started', label: '已立项', phase: '办理阶段' },
  { key: 'flow_executing', label: '流程执行中', phase: '办理阶段' },
  { key: 'pending_confirm', label: '待客户确认', phase: '办理阶段' },
  { key: 'process_done', label: '处理完成', phase: '完成阶段' },
  { key: 'ready_for_handover', label: '实际工作准备就绪', phase: '完成阶段' },
];

// ── 组件 ──────────────────────────────────────────────
export default function OrderDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [order, setOrder] = useState(null);
  const [flow, setFlow] = useState(null);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [templates, setTemplates] = useState([]);
  const [executors, setExecutors] = useState([]);

  // modal: '' | 'material' | 'contract' | 'confirm_payment' | 'start_flow' | 'submit_step' | 'customer_confirm' | 'rollback' | 'escalate' | 'resolve'
  const [modal, setModal] = useState('');
  const [form, setForm] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const fetchData = async () => {
    try {
      setLoading(true);
      const ord = await api.getOrder(id);
      setOrder(ord);
      try { setFlow(await api.getFlowInstance(id)); } catch { setFlow(null); }
      setLogs(await api.getStatusLog(id));
    } catch (e) {
      setError('加载失败: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, [id]);

  const openModal = async (type) => {
    setError('');
    setForm({});
    setModal(type);
    if (type === 'start_flow') {
      try {
        const types = await api.getBusinessTypes();
        const bt = types.find(t => t.code === order.business_type) || types[0];
        if (bt) {
          const tmpl = await api.getFlowTemplates(bt.id);
          setTemplates(tmpl);
        }
        const execs = await api.getExecutors();
        setExecutors(execs);
      } catch (e) { setError(e.message); }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      switch (modal) {
        case 'material':
          await api.addMaterial(id, { material_name: form.name, material_type: 'send', description: form.desc });
          // 自动推进状态：洽谈中 → 资料待提供
          await api.updateCaseStatus(id, { action: '发送资料' });
          break;
        case 'contract':
          await api.createOrUpdateContract(id, {
            contract_no: form.contract_no,
            contract_amount: parseFloat(form.contract_amount) || undefined,
            paid_amount: parseFloat(form.paid_amount) || undefined,
            payment_method: form.payment_method,
          });
          // 自动推进状态：资料待提供 → 待签约付款
          await api.updateCaseStatus(id, { action: '更新跟进结果' });
          break;
        case 'confirm_payment':
          await api.updateCaseStatus(id, { action: '确认签约付款完成' });
          break;
        case 'start_flow':
          await api.startFlow(id, {
            template_id: parseInt(form.template_id),
            executor_id: parseInt(form.executor_id),
          });
          break;
        case 'submit_step':
          await api.submitStep(id, form.result || '');
          break;
        case 'customer_confirm':
          await api.customerConfirm(id);
          break;
        case 'rollback':
          await api.rollbackStep(id, form.reason || '');
          break;
        case 'escalate':
          await api.escalateOrder(id, form.reason);
          break;
        case 'confirm_handover':
          await api.updateCaseStatus(id, { action: '确认移交' });
          break;
        default:
          break;
      }
      setModal('');
      await fetchData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="loading"><div className="spinner"></div> 加载中...</div>;
  if (!order) return <div className="page-body">业务单不存在</div>;

  const sec = order.secondary_status;
  const pri = order.primary_status;
  const isEscalated = pri === 'escalated';
  const isCompleted = pri === 'completed';
  const isManager = user?.roles?.includes('manager');

  // 当前步骤在主干中的索引（升级时隐藏进度）
  const currentIdx = MAIN_STEPS.findIndex(s => s.key === sec);

  return (
    <>
      <header className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <button className="btn btn-secondary btn-sm" onClick={() => navigate('/orders')}>← 返回</button>
          <div>
            <h2 style={{ marginBottom: '2px' }}>{order.title}</h2>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{order.order_no}</span>
          </div>
          <span className={`badge badge-${pri}`}>{PRIMARY_LABEL[pri] || pri}</span>
          {isEscalated && <span className="badge-escalated-pulse">⚠ 升级处理中</span>}
        </div>
        <div className="btn-group">
          {!isEscalated && !isCompleted && (
            <button className="btn btn-danger btn-sm" onClick={() => openModal('escalate')}>⚠️ 发起升级</button>
          )}
        </div>
      </header>

      <div className="page-body">

        {/* ── 主干进度条 ── */}
        {!isEscalated && (
          <div className="card" style={{ marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3>业务进度</h3>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                {PRIMARY_LABEL[pri]} · {STATUS_LABEL[sec] || sec}
              </span>
            </div>
            <div className="main-progress">
              {MAIN_STEPS.map((step, idx) => {
                const done = idx < currentIdx;
                const active = idx === currentIdx;
                return (
                  <div key={step.key} className={`mp-step ${done ? 'done' : active ? 'active' : ''}`}>
                    <div className="mp-dot">{done ? '✓' : idx + 1}</div>
                    <div className="mp-label">{step.label}</div>
                    <div className="mp-phase">{step.phase}</div>
                    {idx < MAIN_STEPS.length - 1 && <div className={`mp-line ${done ? 'done' : ''}`} />}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* ── 升级处理提示横幅 ── */}
        {isEscalated && (
          <div className="escalation-banner">
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <span style={{ fontSize: '22px' }}>⚠️</span>
              <div>
                <div style={{ fontWeight: 700, color: 'var(--danger)' }}>该业务单正处于升级处理状态</div>
                <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  中断前状态：{STATUS_LABEL[order.escalation_interrupted_status] || '—'}
                  {order.escalation_interrupted_step && `（执行步骤 ${order.escalation_interrupted_step}）`}
                </div>
              </div>
            </div>
            {isManager && (
              <button className="btn btn-primary btn-sm" onClick={() => navigate('/escalations')}>
                前往处理 →
              </button>
            )}
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: '20px' }}>

          {/* ── 左列 ── */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>

            {/* 基本信息 */}
            <div className="card">
              <h3 style={{ marginBottom: '16px' }}>基本信息</h3>
              <div className="detail-grid">
                <div className="detail-item"><label>关联客户</label><div className="value">{order.customer_name}</div></div>
                <div className="detail-item"><label>业务员</label><div className="value">{order.salesperson_name}</div></div>
                <div className="detail-item"><label>执行人</label><div className="value">{order.executor_name || '—'}</div></div>
                <div className="detail-item"><label>合同金额</label><div className="value">{order.contract_amount ? `¥ ${order.contract_amount.toLocaleString()}` : '—'}</div></div>
                <div className="detail-item"><label>已付金额</label><div className="value">{order.paid_amount ? `¥ ${order.paid_amount.toLocaleString()}` : '—'}</div></div>
                <div className="detail-item"><label>创建时间</label><div className="value">{new Date(order.created_at).toLocaleDateString('zh-CN')}</div></div>
              </div>
              {order.description && (
                <div style={{ marginTop: '12px', padding: '10px', background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)', fontSize: '13px', color: 'var(--text-secondary)' }}>
                  {order.description}
                </div>
              )}
            </div>

            {/* 操作面板 */}
            {!isEscalated && !isCompleted && (
              <div className="card">
                <h3 style={{ marginBottom: '16px' }}>当前操作</h3>
                <ActionPanel
                  sec={sec}
                  flow={flow}
                  isManager={isManager}
                  openModal={openModal}
                />
              </div>
            )}

            {/* 流程执行进度 */}
            {flow && (
              <div className="card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                  <h3>流程步骤 ({flow.current_step}/{flow.total_steps})</h3>
                  {flow.executor_name && (
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>执行人：{flow.executor_name}</span>
                  )}
                </div>
                <div className="steps-timeline">
                  {flow.step_records
                    .slice()
                    .sort((a, b) => a.step_order - b.step_order)
                    .map(step => (
                      <div key={step.id} className={`step-item ${step.status === 'completed' ? 'completed' : step.status === 'in_progress' ? 'active' : ''}`}>
                        <div className="step-dot">{step.status === 'completed' ? '✓' : step.step_order}</div>
                        <div className="step-label">{step.step_name}</div>
                        {step.result && <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '4px', maxWidth: '100px', overflow: 'hidden', textOverflow: 'ellipsis' }}>{step.result}</div>}
                      </div>
                    ))}
                </div>
              </div>
            )}
          </div>

          {/* ── 右列：状态日志 ── */}
          <div className="card" style={{ height: 'fit-content' }}>
            <h3 style={{ marginBottom: '16px' }}>流转记录</h3>
            {logs.length === 0
              ? <div style={{ color: 'var(--text-muted)', fontSize: '13px' }}>暂无记录</div>
              : (
                <div className="log-list">
                  {logs.slice().reverse().map(lg => (
                    <div key={lg.id} className="log-item">
                      <div className="log-dot" />
                      <div style={{ flex: 1 }}>
                        <div style={{ fontWeight: 600, fontSize: '13px' }}>{lg.action}</div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)', margin: '2px 0' }}>
                          {lg.from_status ? `${STATUS_LABEL[lg.from_status] || lg.from_status} → ` : ''}
                          <span style={{ color: 'var(--accent)' }}>{STATUS_LABEL[lg.to_status] || lg.to_status}</span>
                        </div>
                        {lg.remark && <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{lg.remark}</div>}
                        <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                          {new Date(lg.created_at).toLocaleString('zh-CN')}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )
            }
          </div>
        </div>
      </div>

      {/* ── 模态框 ── */}
      {modal && (
        <div className="modal-overlay" onMouseDown={() => setModal('')}>
          <div className="modal" onMouseDown={e => e.stopPropagation()}>
            <ModalContent
              modal={modal}
              form={form}
              setForm={setForm}
              error={error}
              submitting={submitting}
              onSubmit={handleSubmit}
              onClose={() => setModal('')}
              order={order}
              flow={flow}
              templates={templates}
              executors={executors}
            />
          </div>
        </div>
      )}
    </>
  );
}

// ── 操作面板 ─────────────────────────────────────────
function ActionPanel({ sec, flow, isManager, openModal }) {
  const panels = {
    // 意向阶段
    negotiating: (
      <div className="action-panel">
        <div className="action-hint">💬 当前：洽谈中。发送资料后进入下一环节。</div>
        <button className="btn btn-primary" onClick={() => openModal('material')}>📋 记录资料发送</button>
      </div>
    ),
    material_pending: (
      <div className="action-panel">
        <div className="action-hint">📦 当前：资料待提供。请完善签约付款信息。</div>
        <button className="btn btn-primary" onClick={() => openModal('contract')}>📝 录入签约付款信息</button>
      </div>
    ),
    pending_contract: (
      <div className="action-panel">
        <div className="action-hint">💰 当前：待签约付款。确认付款完成后将正式立项。</div>
        <button className="btn btn-success" onClick={() => openModal('confirm_payment')}>✅ 确认签约付款完成</button>
      </div>
    ),
    project_started: (
      <div className="action-panel">
        <div className="action-hint">🚀 当前：已立项。选择流程模板并分配执行人，启动流程。</div>
        <button className="btn btn-primary" onClick={() => openModal('start_flow')}>▶ 分配执行流程</button>
      </div>
    ),
    flow_executing: flow ? (
      <div className="action-panel">
        <div className="action-hint">
          ⚙️ 正在执行步骤 <strong>{flow.current_step}/{flow.total_steps}</strong>：
          {flow.step_records.find(s => s.step_order === flow.current_step)?.step_name}
        </div>
        <div className="btn-group">
          <button className="btn btn-primary" onClick={() => openModal('submit_step')}>✅ 提交当前步骤</button>
          {flow.current_step > 1 && (
            <button className="btn btn-secondary" onClick={() => openModal('rollback')}>↩ 退回上一步</button>
          )}
        </div>
      </div>
    ) : <div className="action-hint">流程实例加载中...</div>,
    pending_confirm: (
      <div className="action-panel">
        <div className="action-hint">🕐 当前：待客户确认。确认通过后将继续或完成流程。</div>
        <button className="btn btn-success" onClick={() => openModal('customer_confirm')}>✅ 客户已确认通过</button>
      </div>
    ),
    process_done: (
      <div className="action-panel">
        <div className="action-hint">🎉 处理完成。请确认移交准备就绪。</div>
        <button className="btn btn-success" onClick={() => openModal('confirm_handover')}>确认移交准备完成</button>
      </div>
    ),
  };

  return panels[sec] || (
    <div className="action-hint" style={{ color: 'var(--text-muted)' }}>当前状态无可用操作</div>
  );
}

// ── 模态框内容 ────────────────────────────────────────
function ModalContent({ modal, form, setForm, error, submitting, onSubmit, onClose, order, flow, templates, executors }) {
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const titles = {
    material: '📋 记录资料发送',
    contract: '📝 录入签约付款信息',
    confirm_payment: '✅ 确认签约付款完成',
    start_flow: '▶ 分配执行流程',
    submit_step: '✅ 提交当前步骤',
    customer_confirm: '🤝 客户确认通过',
    rollback: '↩ 退回上一步',
    escalate: '⚠️ 发起升级处理',
    confirm_handover: '🤝 确认移交准备完成',
  };

  const currentStepName = flow?.step_records?.find(s => s.step_order === flow?.current_step)?.step_name;

  return (
    <form onSubmit={onSubmit}>
      <h3 style={{ marginBottom: '20px' }}>{titles[modal] || modal}</h3>

      {error && <div className="error-msg" style={{ marginBottom: '16px' }}>{error}</div>}

      {modal === 'material' && (
        <>
          <div className="form-group">
            <label>资料名称 *</label>
            <input className="form-input" value={form.name || ''} onChange={e => set('name', e.target.value)} required />
          </div>
          <div className="form-group">
            <label>说明</label>
            <textarea className="form-textarea" value={form.desc || ''} onChange={e => set('desc', e.target.value)} />
          </div>
        </>
      )}

      {modal === 'contract' && (
        <>
          <div className="form-row">
            <div className="form-group">
              <label>合同编号</label>
              <input className="form-input" value={form.contract_no || ''} onChange={e => set('contract_no', e.target.value)} />
            </div>
            <div className="form-group">
              <label>付款方式</label>
              <select className="form-select" value={form.payment_method || ''} onChange={e => set('payment_method', e.target.value)}>
                <option value="">请选择</option>
                <option value="transfer">银行转账</option>
                <option value="wechat">微信</option>
                <option value="alipay">支付宝</option>
                <option value="cash">现金</option>
              </select>
            </div>
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>合同金额 (¥)</label>
              <input className="form-input" type="number" value={form.contract_amount || ''} onChange={e => set('contract_amount', e.target.value)} />
            </div>
            <div className="form-group">
              <label>已付金额 (¥)</label>
              <input className="form-input" type="number" value={form.paid_amount || ''} onChange={e => set('paid_amount', e.target.value)} />
            </div>
          </div>
        </>
      )}

      {modal === 'confirm_payment' && (
        <>
          <p style={{ marginBottom: '16px', color: 'var(--text-secondary)', fontSize: '13px' }}>
            确认签约付款完成后，业务单将流转至「已立项」状态，请确认以下金额无误。
          </p>
          <div className="form-row">
            <div className="form-group">
              <label>最终合同金额 (¥)</label>
              <input className="form-input" type="number" value={form.contract_amount || order.contract_amount || ''} onChange={e => set('contract_amount', e.target.value)} />
            </div>
            <div className="form-group">
              <label>已付金额 (¥)</label>
              <input className="form-input" type="number" value={form.paid_amount || order.paid_amount || ''} onChange={e => set('paid_amount', e.target.value)} />
            </div>
          </div>
        </>
      )}

      {modal === 'start_flow' && (
        <>
          <div className="form-group">
            <label>选择流程模板 *</label>
            <select className="form-select" value={form.template_id || ''} onChange={e => set('template_id', e.target.value)} required>
              <option value="">请选择模板</option>
              {templates.map(t => (
                <option key={t.id} value={t.id}>{t.name}（{t.steps?.length || 0} 步）</option>
              ))}
            </select>
          </div>
          {form.template_id && (
            <div style={{ marginBottom: '16px', padding: '10px', background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)', fontSize: '12px' }}>
              {templates.find(t => t.id === parseInt(form.template_id))?.steps?.map(s => (
                <div key={s.id} style={{ padding: '3px 0', color: 'var(--text-secondary)' }}>
                  {s.step_order}. {s.name}{s.need_customer_confirm ? ' 🔔' : ''}
                </div>
              ))}
            </div>
          )}
          <div className="form-group">
            <label>分配执行人 *</label>
            <select className="form-select" value={form.executor_id || ''} onChange={e => set('executor_id', e.target.value)} required>
              <option value="">请选择执行人</option>
              {executors.map(u => (
                <option key={u.id} value={u.id}>{u.display_name} ({u.username})</option>
              ))}
            </select>
          </div>
        </>
      )}

      {modal === 'submit_step' && (
        <>
          <p style={{ marginBottom: '12px', color: 'var(--text-secondary)', fontSize: '13px' }}>
            正在提交步骤 <strong>{flow?.current_step}/{flow?.total_steps}</strong>：{currentStepName}
          </p>
          <div className="form-group">
            <label>处理结果备注</label>
            <textarea className="form-textarea" value={form.result || ''} onChange={e => set('result', e.target.value)} placeholder="填写该步骤的处理情况..." />
          </div>
        </>
      )}

      {modal === 'customer_confirm' && (
        <p style={{ marginBottom: '20px', color: 'var(--text-secondary)', fontSize: '14px' }}>
          确认客户已通过当前节点确认？流程将继续往下推进。
        </p>
      )}

      {modal === 'confirm_handover' && (
        <p style={{ marginBottom: '20px', color: 'var(--text-secondary)', fontSize: '14px' }}>
          确认该业务的所有资料已齐备，且满足移交至实际业务系统的条件？确认后将推进至「实际工作准备就绪」。
        </p>
      )}

      {modal === 'rollback' && (
        <div className="form-group">
          <label>退回原因 *</label>
          <textarea className="form-textarea" value={form.reason || ''} onChange={e => set('reason', e.target.value)} required placeholder="说明为什么需要退回..." />
        </div>
      )}

      {modal === 'escalate' && (
        <>
          <p style={{ marginBottom: '12px', color: 'var(--text-secondary)', fontSize: '13px' }}>
            升级处理后，该业务单将被挂起，需要管理者介入处理后才能恢复流程。
          </p>
          <div className="form-group">
            <label>升级原因 *</label>
            <textarea className="form-textarea" value={form.reason || ''} onChange={e => set('reason', e.target.value)} required placeholder="详细说明卡点或升级原因..." style={{ minHeight: '100px' }} />
          </div>
        </>
      )}

      <div className="modal-actions">
        <button type="button" className="btn btn-secondary" onClick={onClose}>取消</button>
        <button type="submit" className={`btn ${modal === 'escalate' || modal === 'rollback' ? 'btn-danger' : 'btn-primary'}`} disabled={submitting}>
          {submitting ? '提交中...' : '确认'}
        </button>
      </div>
    </form>
  );
}
