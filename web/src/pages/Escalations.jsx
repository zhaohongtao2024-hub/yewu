import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';

const STATUS_LABEL = {
  negotiating: '洽谈中', material_pending: '资料待提供', pending_contract: '待签约付款',
  project_started: '已立项', flow_executing: '流程执行中', pending_confirm: '待客户确认',
  escalation: '升级处理中', process_done: '处理完成', ready_for_handover: '实际工作准备就绪',
};

export default function Escalations() {
  const navigate = useNavigate();
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('pending'); // 'pending' | 'resolved'
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({ handler_opinion: '', resolution: '', new_executor_id: '', restore_flow: true });
  const [executors, setExecutors] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const fetchList = async () => {
    try {
      setLoading(true);
      const data = await api.getEscalations({ status_filter: filter });
      setList(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchList(); }, [filter]);

  const openResolve = async (esc) => {
    setSelected(esc);
    setForm({ handler_opinion: '', resolution: '', new_executor_id: '', restore_flow: true });
    setError('');
    try {
      const execs = await api.getExecutors();
      setExecutors(execs);
    } catch {}
  };

  const handleResolve = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      await api.resolveEscalation(selected.id, {
        handler_opinion: form.handler_opinion,
        resolution: form.resolution,
        new_executor_id: form.new_executor_id ? parseInt(form.new_executor_id) : undefined,
        restore_flow: form.restore_flow,
      });
      setSelected(null);
      fetchList();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <header className="page-header">
        <h2>升级处理</h2>
        <div className="btn-group">
          <button className={`btn ${filter === 'pending' ? 'btn-primary' : 'btn-secondary'} btn-sm`} onClick={() => setFilter('pending')}>
            待处理
          </button>
          <button className={`btn ${filter === 'resolved' ? 'btn-primary' : 'btn-secondary'} btn-sm`} onClick={() => setFilter('resolved')}>
            已处理
          </button>
        </div>
      </header>

      <div className="page-body">
        {error && <div className="error-msg" style={{ marginBottom: '16px' }}>{error}</div>}

        {loading ? (
          <div className="loading"><div className="spinner" /> 加载中...</div>
        ) : list.length === 0 ? (
          <div className="empty-state">
            <div className="icon">✅</div>
            <p>{filter === 'pending' ? '暂无待处理的升级记录' : '暂无已处理记录'}</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {list.map(esc => (
              <div key={esc.id} className="card escalation-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
                      <span className={`badge ${esc.status === 'pending' ? 'badge-escalated' : 'badge-completed'}`}>
                        {esc.status === 'pending' ? '⚠ 待处理' : '✓ 已处理'}
                      </span>
                      <span style={{ fontSize: '13px', fontWeight: 600 }}>业务单 #{esc.case_id}</span>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {new Date(esc.created_at).toLocaleString('zh-CN')}
                      </span>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px', marginBottom: '10px' }}>
                      <div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>发起人</div>
                        <div style={{ fontSize: '13px' }}>{esc.initiator_name || `用户 #${esc.triggered_by}`}</div>
                      </div>
                      <div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>中断节点</div>
                        <div style={{ fontSize: '13px' }}>
                          {STATUS_LABEL[esc.interrupted_status] || esc.interrupted_status}
                          {esc.interrupted_step ? `（步骤 ${esc.interrupted_step}）` : ''}
                        </div>
                      </div>
                      {esc.handler_name && (
                        <div>
                          <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>处理人</div>
                          <div style={{ fontSize: '13px' }}>{esc.handler_name}</div>
                        </div>
                      )}
                    </div>

                    <div style={{ padding: '8px 12px', background: 'var(--danger-bg)', borderRadius: 'var(--radius-sm)', borderLeft: '3px solid var(--danger)', marginBottom: '8px' }}>
                      <div style={{ fontSize: '11px', color: 'var(--danger)', marginBottom: '2px', fontWeight: 600 }}>升级原因</div>
                      <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{esc.trigger_reason}</div>
                    </div>

                    {esc.resolution && (
                      <div style={{ padding: '8px 12px', background: 'var(--success-bg)', borderRadius: 'var(--radius-sm)', borderLeft: '3px solid var(--success)' }}>
                        <div style={{ fontSize: '11px', color: 'var(--success)', marginBottom: '2px', fontWeight: 600 }}>处理意见</div>
                        <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{esc.resolution}</div>
                      </div>
                    )}
                  </div>

                  <div className="btn-group" style={{ marginLeft: '16px', flexShrink: 0 }}>
                    <button className="btn btn-secondary btn-sm" onClick={() => navigate(`/orders/${esc.case_id}`)}>
                      查看业务单
                    </button>
                    {esc.status === 'pending' && (
                      <button className="btn btn-primary btn-sm" onClick={() => openResolve(esc)}>
                        处理
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 处理弹窗 */}
      {selected && (
        <div className="modal-overlay" onMouseDown={() => setSelected(null)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()}>
            <form onSubmit={handleResolve}>
              <h3 style={{ marginBottom: '6px' }}>处理升级记录</h3>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '20px' }}>
                业务单 #{selected.case_id} · 中断于「{STATUS_LABEL[selected.interrupted_status] || selected.interrupted_status}」
              </p>

              {error && <div className="error-msg" style={{ marginBottom: '16px' }}>{error}</div>}

              <div style={{ padding: '10px 12px', background: 'var(--danger-bg)', borderRadius: 'var(--radius-sm)', marginBottom: '16px', fontSize: '13px' }}>
                <strong style={{ color: 'var(--danger)' }}>升级原因：</strong>{selected.trigger_reason}
              </div>

              <div className="form-group">
                <label>处理意见 *</label>
                <textarea
                  className="form-textarea"
                  value={form.handler_opinion}
                  onChange={e => setForm(f => ({ ...f, handler_opinion: e.target.value }))}
                  required
                  placeholder="处理意见..."
                  style={{ minHeight: '80px' }}
                />
              </div>

              <div className="form-group">
                <label>解决方案 *</label>
                <textarea
                  className="form-textarea"
                  value={form.resolution}
                  onChange={e => setForm(f => ({ ...f, resolution: e.target.value }))}
                  required
                  placeholder="记录升级原因的解决方案和后续安排..."
                  style={{ minHeight: '80px' }}
                />
              </div>

              <div className="form-group">
                <label>重新指派执行人（可选）</label>
                <select
                  className="form-select"
                  value={form.new_executor_id}
                  onChange={e => setForm(f => ({ ...f, new_executor_id: e.target.value }))}
                >
                  <option value="">保持原执行人</option>
                  {executors.map(u => (
                    <option key={u.id} value={u.id}>{u.display_name} ({u.username})</option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={form.restore_flow}
                    onChange={e => setForm(f => ({ ...f, restore_flow: e.target.checked }))}
                    style={{ width: '16px', height: '16px', accentColor: 'var(--accent)' }}
                  />
                  处理完成后恢复流程到中断节点
                </label>
                {!form.restore_flow && (
                  <div style={{ marginTop: '6px', fontSize: '12px', color: 'var(--warning)' }}>
                    ⚠ 不恢复流程时，业务单将保持升级处理状态，需手动操作
                  </div>
                )}
              </div>

              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setSelected(null)}>取消</button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? '提交中...' : '确认处理'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
