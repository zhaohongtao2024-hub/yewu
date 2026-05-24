/**
 * Users.jsx — 用户管理页面 (PC 端)
 *
 * 功能：
 * - 用户列表展示（姓名、用户名、电话、角色标签、状态）
 * - 新建用户弹窗（姓名、用户名、密码、电话、角色勾选）
 * - 编辑用户信息 + 角色重新分配
 * - 角色可多选：业务员 / 执行人 / 管理者
 * - 客户账号由「客户管理」模块创建客户时自动生成，此页面不支持手动创建
 */

import { useState, useEffect } from 'react';
import { api } from '../api';

// 角色中文映射
const ROLE_LABELS = {
  customer: '客户',
  salesperson: '业务员',
  executor: '执行人',
  manager: '管理者',
};

// 角色标签颜色样式
const ROLE_BADGE = {
  customer: 'badge-intention',
  salesperson: 'badge-processing',
  executor: 'badge-completed',
  manager: 'badge-escalated',
};

// 可创建/分配的内部角色（客户角色由客户管理模块自动生成）
const INTERNAL_ROLES = ['salesperson', 'executor', 'manager'];
const ROLE_ICONS = { salesperson: '💼', executor: '⚙️', manager: '👑' };

export default function Users() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);   // 新建弹窗
  const [editModal, setEditModal] = useState(null);     // 编辑弹窗：user 对象 or null

  // ── 新建表单 ──
  const [form, setForm] = useState({
    username: '', password: '', display_name: '', phone: '',
    roles: ['salesperson'],
  });

  // ── 编辑表单 ──
  const [editForm, setEditForm] = useState({
    display_name: '', phone: '', is_active: true, roles: [],
  });

  const fetchUsers = async () => {
    try {
      const res = await api.getUsers();
      setUsers(res);
    } catch (e) {
      console.error('加载用户失败', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchUsers(); }, []);

  // ── 角色多选逻辑（仅限内部角色）──
  const toggleRole = (roles, role) => {
    if (roles.includes(role)) {
      return roles.filter(r => r !== role);
    } else {
      return [...roles, role];
    }
  };

  // ── 新建提交 ──
  const handleCreate = async (e) => {
    e.preventDefault();
    if (form.roles.length === 0) {
      alert('请至少选择一个角色');
      return;
    }
    try {
      const submitData = {
        username: form.username,
        password: form.password,
        display_name: form.display_name,
        phone: form.phone || null,
        roles: form.roles,
      };
      await api.createUser(submitData);
      setShowModal(false);
      setForm({ username: '', password: '', display_name: '', phone: '', roles: ['salesperson'] });
      fetchUsers();
    } catch (e) {
      alert(e.message);
    }
  };

  // ── 打开编辑弹窗 ──
  const openEdit = (user) => {
    setEditForm({
      display_name: user.display_name,
      phone: user.phone || '',
      is_active: user.is_active,
      roles: [...user.roles],
    });
    setEditModal(user);
  };

  // ── 编辑提交 ──
  const handleEdit = async (e) => {
    e.preventDefault();
    if (editForm.roles.length === 0) {
      alert('请至少选择一个角色');
      return;
    }
    try {
      // 先更新基本信息
      await api.updateUser(editModal.id, {
        display_name: editForm.display_name,
        phone: editForm.phone || null,
        is_active: editForm.is_active,
      });
      // 再更新角色
      await api.assignRoles(editModal.id, editForm.roles);
      setEditModal(null);
      fetchUsers();
    } catch (e) {
      alert(e.message);
    }
  };

  // ── 角色复选框组件（仅显示内部角色）──
  const RoleCheckboxes = ({ roles, onChange }) => {
    return (
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginTop: '4px' }}>
        {INTERNAL_ROLES.map(role => {
          const checked = roles.includes(role);
          return (
            <label key={role} className="role-checkbox" style={{
              display: 'flex', alignItems: 'center', gap: '6px',
              cursor: 'pointer',
            }}>
              <input
                type="checkbox"
                checked={checked}
                onChange={() => onChange(toggleRole(roles, role))}
              />
              <span style={{
                padding: '3px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 600,
                background: checked ? 'var(--primary-light)' : 'var(--surface-hover)',
                color: checked ? 'var(--primary)' : 'var(--text-secondary)',
                border: checked ? '1px solid var(--primary)' : '1px solid var(--border)',
                transition: 'all 0.2s'
              }}>
                {ROLE_ICONS[role]} {ROLE_LABELS[role]}
              </span>
            </label>
          );
        })}
      </div>
    );
  };

  return (
    <>
      <header className="page-header">
        <h2>用户管理</h2>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>+ 新建用户</button>
      </header>

      <div className="page-body">
        {loading ? (
          <div className="loading"><div className="spinner"></div> 加载中...</div>
        ) : users.length === 0 ? (
          <div className="empty-state">
            <div className="icon">👥</div>
            <p>暂无用户数据</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>姓名</th>
                  <th>用户名</th>
                  <th>电话</th>
                  <th>角色</th>
                  <th>状态</th>
                  <th>创建时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id}>
                    <td style={{ fontWeight: 500 }}>{u.display_name}</td>
                    <td style={{ fontFamily: 'monospace', color: 'var(--text-secondary)' }}>{u.username}</td>
                    <td>{u.phone || '-'}</td>
                    <td>
                      <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                        {u.roles.map(r => (
                          <span key={r} className={`badge ${ROLE_BADGE[r] || ''}`}>
                            {ROLE_LABELS[r] || r}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td>
                      <span style={{
                        color: u.is_active ? 'var(--success)' : 'var(--text-secondary)',
                        fontWeight: 600, fontSize: '12px'
                      }}>
                        {u.is_active ? '● 启用' : '○ 禁用'}
                      </span>
                    </td>
                    <td>{new Date(u.created_at).toLocaleDateString()}</td>
                    <td>
                      <button className="btn btn-sm btn-primary" onClick={() => openEdit(u)}>
                        编辑
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ── 新建用户弹窗 ── */}
      {showModal && (
        <div className="modal-overlay" onMouseDown={() => setShowModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()}>
            <h3>新建用户</h3>
            <form onSubmit={handleCreate} autoComplete="off">
              {/* 角色分配 */}
              <div className="form-group">
                <label>角色分配 *</label>
                <div style={{
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  padding: '12px 16px',
                }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    💡 可多选业务员、执行人、管理者。客户账号请在「客户管理」中添加客户时自动创建。
                  </div>
                  <RoleCheckboxes roles={form.roles} onChange={(newRoles) => setForm({...form, roles: newRoles})} />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>姓名 *</label>
                  <input className="form-input" required placeholder="真实姓名" autoComplete="off"
                    value={form.display_name} onChange={e => setForm({...form, display_name: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>电话号码</label>
                  <input className="form-input" placeholder="手机号" autoComplete="off"
                    value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>用户名 *</label>
                  <input className="form-input" required placeholder="登录账号" minLength={2} autoComplete="off"
                    value={form.username} onChange={e => setForm({...form, username: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>密码 *</label>
                  <input className="form-input" required type="password" placeholder="至少6位" minLength={6} autoComplete="new-password"
                    value={form.password} onChange={e => setForm({...form, password: e.target.value})} />
                </div>
              </div>

              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>取消</button>
                <button type="submit" className="btn btn-primary">创建用户</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ── 编辑用户弹窗 ── */}
      {editModal && (
        <div className="modal-overlay" onMouseDown={() => setEditModal(null)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()}>
            <h3>编辑用户：{editModal.display_name}</h3>
            <form onSubmit={handleEdit} autoComplete="off">
              <div className="form-row">
                <div className="form-group">
                  <label>姓名 *</label>
                  <input className="form-input" required autoComplete="off"
                    value={editForm.display_name} onChange={e => setEditForm({...editForm, display_name: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>电话号码</label>
                  <input className="form-input" autoComplete="off"
                    value={editForm.phone} onChange={e => setEditForm({...editForm, phone: e.target.value})} />
                </div>
              </div>

              <div className="form-group">
                <label>账号状态</label>
                <select className="form-select"
                  value={editForm.is_active ? 'true' : 'false'}
                  onChange={e => setEditForm({...editForm, is_active: e.target.value === 'true'})}>
                  <option value="true">启用</option>
                  <option value="false">禁用</option>
                </select>
              </div>

              <div className="form-group">
                <label>角色分配 *</label>
                <div style={{
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  padding: '12px 16px',
                }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    💡 可多选业务员、执行人、管理者
                  </div>
                  <RoleCheckboxes roles={editForm.roles} onChange={(newRoles) => setEditForm({...editForm, roles: newRoles})} />
                </div>
              </div>

              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setEditModal(null)}>取消</button>
                <button type="submit" className="btn btn-primary">保存修改</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
