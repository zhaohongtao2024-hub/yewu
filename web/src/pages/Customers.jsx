import { useState, useEffect } from 'react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

export default function Customers() {
  const { user } = useAuth();
  const isManager = user.roles.includes('manager');

  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [spMap, setSpMap] = useState({}); // salesperson_id -> display_name 映射

  // Modal
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null); // null=新建, object=编辑
  const EMPTY_FORM = {
    name: '', phone: '', wechat: '', address: '', note: '',
    company_name: '', unified_credit_code: '',
  };
  const [formData, setFormData] = useState({ ...EMPTY_FORM });
  const [editingCompanyId, setEditingCompanyId] = useState(null); // 编辑时记录已有公司 ID

  // Delete confirm
  const [confirmDelete, setConfirmDelete] = useState(null);

  // ── 数据加载 ──

  const fetchCustomers = async () => {
    try {
      const res = await api.getCustomers();
      // 批量加载每个客户的第一个公司名（用于表格展示）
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
    setShowModal(true);
  };

  const openEdit = async (c) => {
    setEditing(c);
    setEditingCompanyId(null);
    setFormData({
      name: c.name,
      phone: c.phone || '',
      wechat: c.wechat || '',
      address: c.address || '',
      note: c.note || '',
      company_name: c._companyName || '',
      unified_credit_code: c._creditCode || '',
    });
    // 加载详情获取完整字段 + 公司信息
    try {
      const detail = await api.getCustomer(c.id);
      const firstCompany = detail.companies?.[0];
      setFormData({
        name: detail.name,
        phone: detail.phone || '',
        wechat: detail.wechat || '',
        address: detail.address || '',
        note: detail.note || '',
        company_name: firstCompany?.company_name || '',
        unified_credit_code: firstCompany?.unified_credit_code || '',
      });
      if (firstCompany) setEditingCompanyId(firstCompany.id);
    } catch (e) { /* use brief data */ }
    setShowModal(true);
  };

  // ── 提交 ──

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      // 分离客户基础字段和公司字段
      const { company_name, unified_credit_code, ...customerFields } = formData;

      // 清理空字符串为 null
      const payload = { ...customerFields };
      Object.keys(payload).forEach(k => {
        if (payload[k] === '') payload[k] = null;
      });
      payload.name = formData.name; // name 不能为 null

      let customerId;
      if (editing) {
        await api.updateCustomer(editing.id, payload);
        customerId = editing.id;
      } else {
        const created = await api.createCustomer(payload);
        customerId = created.id;
      }

      // 处理公司信息：有公司名称则创建/更新 CustomerCompany
      if (company_name && company_name.trim()) {
        const companyPayload = {
          company_name: company_name.trim(),
          unified_credit_code: unified_credit_code?.trim() || null,
        };
        if (editing && editingCompanyId) {
          await api.updateCompany(editingCompanyId, companyPayload);
        } else {
          await api.addCompany(customerId, companyPayload);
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
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ maxWidth: '560px' }}>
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

              {/* 公司信息分隔线 */}
              <div style={{
                borderTop: '1px solid var(--border)',
                margin: '16px 0 12px',
                paddingTop: '12px',
              }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '8px' }}>
                  🏢 公司信息
                  <span style={{ fontSize: '11px', fontWeight: 400, color: 'var(--text-secondary)', marginLeft: '8px' }}>
                    选填 · 将来可接入企查查自动回填
                  </span>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group" style={{ flex: 2 }}>
                  <label>公司全称</label>
                  <input type="text" className="form-input" value={formData.company_name}
                    onChange={e => setFormData({...formData, company_name: e.target.value})}
                    placeholder="如：XX科技有限公司" />
                </div>
                <div className="form-group" style={{ flex: 1 }}>
                  <label>统一社会信用代码</label>
                  <input type="text" className="form-input" value={formData.unified_credit_code}
                    onChange={e => setFormData({...formData, unified_credit_code: e.target.value})}
                    placeholder="18位信用代码" />
                </div>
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
