import { useState, useEffect, useRef } from 'react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

export default function Customers() {
  const { user } = useAuth();
  const isManager = user.roles.includes('manager');

  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [spMap, setSpMap] = useState({});

  // Modal
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const EMPTY_FORM = {
    name: '', phone: '', wechat: '', address: '', note: '',
    company_name: '', unified_credit_code: '', registered_address: '',
    registered_capital: '', legal_person_name: '', business_scope: '',
  };
  const [formData, setFormData] = useState({ ...EMPTY_FORM });
  const [editingCompanyId, setEditingCompanyId] = useState(null);
  // 从企查查抓取到的股东列表，提交时一并写入
  const [qccShareholders, setQccShareholders] = useState([]);

  // 企查查搜索状态
  const [qccSearching, setQccSearching] = useState(false);   // 搜索中
  const [qccLoading, setQccLoading] = useState(false);       // 详情加载中
  const [qccCandidates, setQccCandidates] = useState([]);    // 候选公司列表
  const [showCandidates, setShowCandidates] = useState(false);
  const [qccError, setQccError] = useState('');
  const candidatesRef = useRef(null);

  // Delete confirm
  const [confirmDelete, setConfirmDelete] = useState(null);

  // ── 点击外部关闭候选框 ──
  useEffect(() => {
    const handler = (e) => {
      if (candidatesRef.current && !candidatesRef.current.contains(e.target)) {
        setShowCandidates(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  // ── 数据加载 ──

  const fetchCustomers = async () => {
    try {
      const res = await api.getCustomers();
      const enriched = await Promise.all(res.map(async (c) => {
        try {
          const detail = await api.getCustomer(c.id);
          const firstCompany = detail.companies?.[0];
          return {
            ...c,
            _companyName: firstCompany?.company_name || '',
            _creditCode: firstCompany?.unified_credit_code || '',
          };
        } catch {
          return { ...c, _companyName: '', _creditCode: '' };
        }
      }));
      setCustomers(enriched);
    } catch (e) {
      console.error('Load customers failed', e);
    } finally {
      setLoading(false);
    }
  };

  const loadSpMap = async () => {
    try {
      const sp = await api.getSalespersons();
      const map = {};
      sp.forEach(s => { map[s.id] = s.display_name; });
      setSpMap(map);
    } catch (e) { /* ignore */ }
  };

  useEffect(() => { fetchCustomers(); loadSpMap(); }, []);

  // ── 新建 / 编辑弹窗 ──

  const openCreate = () => {
    setEditing(null);
    setEditingCompanyId(null);
    setFormData({ ...EMPTY_FORM });
    setQccCandidates([]);
    setQccShareholders([]);
    setQccError('');
    setShowModal(true);
  };

  const openEdit = async (c) => {
    setEditing(c);
    setEditingCompanyId(null);
    setQccCandidates([]);
    setQccShareholders([]);
    setQccError('');
    setFormData({
      ...EMPTY_FORM,
      name: c.name,
      phone: c.phone || '',
      wechat: c.wechat || '',
      address: c.address || '',
      note: c.note || '',
      company_name: c._companyName || '',
      unified_credit_code: c._creditCode || '',
    });
    try {
      const detail = await api.getCustomer(c.id);
      const firstCompany = detail.companies?.[0];
      setFormData({
        ...EMPTY_FORM,
        name: detail.name,
        phone: detail.phone || '',
        wechat: detail.wechat || '',
        address: detail.address || '',
        note: detail.note || '',
        company_name: firstCompany?.company_name || '',
        unified_credit_code: firstCompany?.unified_credit_code || '',
        registered_address: firstCompany?.registered_address || '',
        registered_capital: firstCompany?.registered_capital || '',
        legal_person_name: firstCompany?.legal_person_name || '',
        business_scope: firstCompany?.business_scope || '',
      });
      if (firstCompany) setEditingCompanyId(firstCompany.id);
    } catch (e) { /* use brief data */ }
    setShowModal(true);
  };

  // ── 企查查搜索 ──

  const handleQccSearch = async () => {
    const keyword = formData.company_name.trim();
    if (!keyword) {
      setQccError('请先输入公司名称关键词');
      return;
    }
    setQccSearching(true);
    setQccError('');
    setQccCandidates([]);
    setShowCandidates(false);
    try {
      const results = await api.qccSearch(keyword);
      if (!results || results.length === 0) {
        setQccError('未找到匹配的公司，请尝试更精确的名称');
        return;
      }
      setQccCandidates(results);
      setShowCandidates(true);
    } catch (e) {
      setQccError(e.message || '搜索失败，请稍后重试');
    } finally {
      setQccSearching(false);
    }
  };

  // ── 选择候选公司，拉取详情并回填 ──

  const handleSelectCandidate = async (candidate) => {
    setShowCandidates(false);
    setQccLoading(true);
    setQccError('');
    // 先把公司名填入
    setFormData(prev => ({ ...prev, company_name: candidate.name }));
    try {
      const detail = await api.qccDetail(candidate.name, candidate.url);
      // 回填所有能映射的字段
      setFormData(prev => ({
        ...prev,
        company_name: detail.company_name || candidate.name,
        unified_credit_code: detail.unified_credit_code || prev.unified_credit_code,
        registered_address: detail.registered_address || prev.registered_address,
        registered_capital: detail.registered_capital || prev.registered_capital,
        legal_person_name: detail.legal_person_name || prev.legal_person_name,
        business_scope: detail.business_scope || prev.business_scope,
        // 同步地址到客户地址（若为空）
        address: prev.address || detail.registered_address || '',
      }));
      // 保存股东信息，提交时写入
      if (detail.shareholders && detail.shareholders.length > 0) {
        // 标记与法人相同的股东
        const legalPerson = detail.legal_person_name;
        const shareholders = detail.shareholders.map(s => ({
          ...s,
          is_legal_person: legalPerson && s.name === legalPerson,
        }));
        setQccShareholders(shareholders);
      }
    } catch (e) {
      setQccError(`获取详情失败：${e.message}`);
    } finally {
      setQccLoading(false);
    }
  };

  // ── 提交 ──

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const {
        company_name, unified_credit_code,
        registered_address, registered_capital,
        legal_person_name, business_scope,
        ...customerFields
      } = formData;

      // 清理空字符串
      const payload = { ...customerFields };
      Object.keys(payload).forEach(k => {
        if (payload[k] === '') payload[k] = null;
      });
      payload.name = formData.name;

      let customerId;
      if (editing) {
        await api.updateCustomer(editing.id, payload);
        customerId = editing.id;
      } else {
        const created = await api.createCustomer(payload);
        customerId = created.id;
      }

      // 处理公司信息
      if (company_name && company_name.trim()) {
        const companyPayload = {
          company_name: company_name.trim(),
          unified_credit_code: unified_credit_code?.trim() || null,
          registered_address: registered_address?.trim() || null,
          registered_capital: registered_capital?.trim() || null,
          legal_person_name: legal_person_name?.trim() || null,
          business_scope: business_scope?.trim() || null,
        };

        let companyId;
        if (editing && editingCompanyId) {
          await api.updateCompany(editingCompanyId, companyPayload);
          companyId = editingCompanyId;
        } else {
          const newCompany = await api.addCompany(customerId, companyPayload);
          companyId = newCompany.id;
        }

        // 写入股东数据（企查查抓取结果）
        if (qccShareholders.length > 0 && companyId) {
          for (const sh of qccShareholders) {
            try {
              await api.addShareholder(companyId, {
                name: sh.name,
                shareholding_ratio: sh.ratio,
                is_legal_person: sh.is_legal_person || false,
                shareholder_type: 'natural',
              });
            } catch (err) {
              console.warn('写入股东失败:', sh.name, err.message);
            }
          }
        }
      }

      setShowModal(false);
      fetchCustomers();
    } catch (e) {
      alert(e.message);
    }
  };

  const handleDelete = async () => {
    try {
      await api.deleteCustomer(confirmDelete.id);
      setConfirmDelete(null);
      fetchCustomers();
    } catch (e) {
      alert(e.message);
    }
  };

  // ── 渲染 ──

  return (
    <>
      <header className="page-header">
        <h2>客户管理</h2>
        <button className="btn btn-primary" onClick={openCreate}>+ 新建客户</button>
      </header>

      <div className="page-body">
        {loading ? (
          <div className="loading"><div className="spinner"></div> 加载中...</div>
        ) : customers.length === 0 ? (
          <div className="empty-state">
            <div className="icon">🏢</div>
            <p>暂无客户数据</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>客户名称</th>
                  <th>公司名称</th>
                  <th>联系电话</th>
                  <th>微信</th>
                  <th>归属业务员</th>
                  <th>录入时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {customers.map(c => (
                  <tr key={c.id}>
                    <td style={{ fontWeight: 500 }}>{c.name}</td>
                    <td style={{ color: c._companyName ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
                      {c._companyName || '-'}
                    </td>
                    <td>{c.phone || '-'}</td>
                    <td>{c.wechat || '-'}</td>
                    <td>
                      <span className="badge badge-intention">{spMap[c.salesperson_id] || '-'}</span>
                    </td>
                    <td>{new Date(c.created_at).toLocaleString()}</td>
                    <td>
                      <div className="btn-group">
                        <button className="btn btn-sm btn-secondary" onClick={() => openEdit(c)}>编辑</button>
                        <button className="btn btn-sm btn-danger" onClick={() => setConfirmDelete(c)}>删除</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 新建/编辑弹窗 */}
      {showModal && (
        <div className="modal-overlay" onMouseDown={() => setShowModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ maxWidth: '600px', maxHeight: '90vh', overflowY: 'auto' }}>
            <h3>{editing ? '编辑客户' : '新建客户'}</h3>
            <form onSubmit={handleSubmit}>
              {/* 客户基础信息 */}
              <div className="form-row">
                <div className="form-group">
                  <label>客户名称 / 简称 *</label>
                  <input type="text" className="form-input" value={formData.name}
                    onChange={e => setFormData({...formData, name: e.target.value})} required />
                </div>
                <div className="form-group">
                  <label>联系电话 *</label>
                  <input type="text" className="form-input" value={formData.phone}
                    onChange={e => setFormData({...formData, phone: e.target.value})} required
                    placeholder="手机号（同时作为客户登录账号）" />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>微信号</label>
                  <input type="text" className="form-input" value={formData.wechat}
                    onChange={e => setFormData({...formData, wechat: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>地址</label>
                  <input type="text" className="form-input" value={formData.address}
                    onChange={e => setFormData({...formData, address: e.target.value})} />
                </div>
              </div>

              {/* 公司信息 */}
              <div style={{
                borderTop: '1px solid var(--border)',
                margin: '16px 0 12px',
                paddingTop: '12px',
              }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  🏢 公司信息
                  <span style={{ fontSize: '11px', fontWeight: 400, color: 'var(--text-secondary)' }}>
                    输入公司名后点击 🔍 从企查查自动获取
                  </span>
                </div>
              </div>

              {/* 公司名称 + 搜索图标 */}
              <div className="form-group" style={{ position: 'relative' }} ref={candidatesRef}>
                <label>公司全称</label>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <input
                    type="text"
                    className="form-input"
                    style={{ flex: 1 }}
                    value={formData.company_name}
                    onChange={e => {
                      setFormData({...formData, company_name: e.target.value});
                      setQccError('');
                      if (showCandidates) setShowCandidates(false);
                    }}
                    onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); handleQccSearch(); } }}
                    placeholder="如：XX科技有限公司"
                  />
                  {/* 🔍 搜索按钮 */}
                  <button
                    type="button"
                    onClick={handleQccSearch}
                    disabled={qccSearching || qccLoading}
                    title="从企查查搜索公司信息"
                    style={{
                      width: '38px', height: '38px', borderRadius: '8px', border: '1px solid var(--border)',
                      background: 'var(--primary)', color: '#fff', cursor: 'pointer',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '16px', flexShrink: 0,
                      opacity: qccSearching || qccLoading ? 0.6 : 1,
                      transition: 'opacity 0.2s',
                    }}
                  >
                    {qccSearching ? '⏳' : '🔍'}
                  </button>
                </div>

                {/* 候选下拉列表 */}
                {showCandidates && qccCandidates.length > 0 && (
                  <div style={{
                    position: 'absolute', top: '100%', left: 0, right: '46px',
                    background: 'var(--card-bg)',
                    border: '1px solid var(--border)',
                    borderRadius: '8px',
                    boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
                    zIndex: 100,
                    overflow: 'hidden',
                    marginTop: '4px',
                  }}>
                    {qccCandidates.map((c, idx) => (
                      <div
                        key={idx}
                        onClick={() => handleSelectCandidate(c)}
                        style={{
                          padding: '10px 14px',
                          cursor: 'pointer',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          borderBottom: idx < qccCandidates.length - 1 ? '1px solid var(--border)' : 'none',
                          transition: 'background 0.15s',
                          fontSize: '13px',
                        }}
                        onMouseEnter={e => e.currentTarget.style.background = 'var(--hover-bg, rgba(99,102,241,0.08))'}
                        onMouseLeave={e => e.currentTarget.style.background = ''}
                      >
                        <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{c.name}</span>
                        {c.area && <span style={{ color: 'var(--text-secondary)', fontSize: '11px' }}>{c.area}</span>}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* 详情加载提示 */}
              {qccLoading && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--primary)', fontSize: '13px', margin: '4px 0 8px' }}>
                  <div className="spinner" style={{ width: '14px', height: '14px', borderWidth: '2px' }}></div>
                  正在从企查查抓取公司信息...
                </div>
              )}

              {/* 错误提示 */}
              {qccError && (
                <div style={{ padding: '8px 12px', borderRadius: '6px', background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.3)', fontSize: '12px', color: '#ef4444', margin: '4px 0 8px' }}>
                  ⚠️ {qccError}
                </div>
              )}

              {/* 股东预览 */}
              {qccShareholders.length > 0 && (
                <div style={{ padding: '10px 12px', borderRadius: '8px', background: 'var(--primary-light, rgba(99,102,241,0.06))', border: '1px solid var(--primary)', fontSize: '12px', margin: '4px 0 10px' }}>
                  <div style={{ fontWeight: 600, color: 'var(--primary)', marginBottom: '6px' }}>
                    ✅ 已获取股东信息（{qccShareholders.length} 人），提交时自动写入
                  </div>
                  {qccShareholders.slice(0, 5).map((s, i) => (
                    <div key={i} style={{ color: 'var(--text-secondary)', display: 'flex', gap: '8px' }}>
                      <span>{s.name}</span>
                      {s.ratio != null && <span style={{ color: 'var(--primary)' }}>{s.ratio}%</span>}
                      {s.is_legal_person && <span style={{ color: '#10b981' }}>（法人）</span>}
                    </div>
                  ))}
                  {qccShareholders.length > 5 && <div style={{ color: 'var(--text-secondary)' }}>...等共 {qccShareholders.length} 位股东</div>}
                </div>
              )}

              {/* 信用代码 */}
              <div className="form-row">
                <div className="form-group">
                  <label>统一社会信用代码</label>
                  <input type="text" className="form-input" value={formData.unified_credit_code}
                    onChange={e => setFormData({...formData, unified_credit_code: e.target.value})}
                    placeholder="18位信用代码" />
                </div>
                <div className="form-group">
                  <label>注册资本</label>
                  <input type="text" className="form-input" value={formData.registered_capital}
                    onChange={e => setFormData({...formData, registered_capital: e.target.value})}
                    placeholder="如：1000万人民币" />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>法定代表人</label>
                  <input type="text" className="form-input" value={formData.legal_person_name}
                    onChange={e => setFormData({...formData, legal_person_name: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>注册地址</label>
                  <input type="text" className="form-input" value={formData.registered_address}
                    onChange={e => setFormData({...formData, registered_address: e.target.value})} />
                </div>
              </div>

              <div className="form-group">
                <label>经营范围</label>
                <textarea className="form-textarea" rows={3} value={formData.business_scope}
                  onChange={e => setFormData({...formData, business_scope: e.target.value})}
                  placeholder="从企查查自动获取，或手动填写" />
              </div>

              {!editing && (
                <div style={{ padding: '8px 12px', borderRadius: '6px', background: 'var(--primary-light)', border: '1px solid var(--primary)', fontSize: '11px', color: 'var(--primary)', marginBottom: '12px' }}>
                  💡 创建客户后将自动归属当前业务员。填写手机号时会自动为客户创建登录账号（手机号为用户名，后6位为密码）。
                </div>
              )}

              <div className="form-group">
                <label>备注</label>
                <textarea className="form-textarea" value={formData.note}
                  onChange={e => setFormData({...formData, note: e.target.value})}></textarea>
              </div>

              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>取消</button>
                <button type="submit" className="btn btn-primary">{editing ? '保存修改' : '创建客户'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 删除确认 */}
      {confirmDelete && (
        <div className="modal-overlay" onMouseDown={() => setConfirmDelete(null)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ width: '400px' }}>
            <h3 style={{ color: 'var(--danger)' }}>确认删除</h3>
            <p style={{ margin: '16px 0', color: 'var(--text-secondary)' }}>
              确定要删除客户 <strong style={{ color: 'var(--text-primary)' }}>「{confirmDelete.name}」</strong> 吗？
            </p>
            <div className="modal-actions">
              <button className="btn btn-secondary" onClick={() => setConfirmDelete(null)}>取消</button>
              <button className="btn btn-danger" onClick={handleDelete}>确认删除</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
