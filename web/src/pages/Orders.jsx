import { useState, useEffect, useMemo } from 'react';
import { api } from '../api';
import { useNavigate } from 'react-router-dom';

const statusMap = {
  'intention': 'badge-intention',
  'processing': 'badge-processing',
  'escalated': 'badge-escalated',
  'completed': 'badge-completed',
};

const statusText = {
  'intention': '意向阶段',
  'processing': '办理阶段',
  'escalated': '升级处理',
  'completed': '完成阶段',
};

const secondaryStatusText = {
  'negotiating': '洽谈中',
  'material_pending': '资料待提供',
  'pending_contract': '待签约付款',
  'project_started': '已立项',
  'flow_executing': '流程执行中',
  'pending_confirm': '待客户确认',
  'escalation': '升级处理',
  'process_done': '处理完成',
  'ready_for_handover': '实际工作准备就绪',
};

export default function Orders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const navigate = useNavigate();

  // For modal
  const [customers, setCustomers] = useState([]);
  const [bizTypes, setBizTypes] = useState([]);
  const [formData, setFormData] = useState({
    title: '',
    customer_id: '',
    business_type: '',
    business_subtype: '',
    description: ''
  });

  const fetchOrders = async () => {
    try {
      const res = await api.getOrders();
      setOrders(res);
    } catch (e) {
      console.error('Load orders failed', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, []);

  const openModal = async () => {
    try {
      const [cRes, bRes] = await Promise.all([
        api.getCustomers(),
        api.getBusinessTypes()
      ]);
      setCustomers(cRes);
      setBizTypes(bRes);
      
      const cats = bRes.filter(b => b.parent_id === null);
      if (cats.length > 0) {
        setSelectedCategory(cats[0].code);
        const subs = bRes.filter(b => b.parent_id === cats[0].id);
        setFormData(f => ({ 
          ...f, 
          customer_id: cRes.length > 0 ? cRes[0].id : '', 
          business_type: subs.length > 0 ? subs[0].code : '', 
          business_subtype: '' 
        }));
      }
      setShowModal(true);
    } catch (e) {
      alert("加载依赖数据失败: " + e.message);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      // 将二级业务类型 code 转为 id
      const selectedBt = bizTypes.find(b => b.code === formData.business_type);
      const businessTypeIds = selectedBt ? [selectedBt.id] : [];

      await api.createOrder({
        title: formData.title,
        customer_id: Number(formData.customer_id),
        description: formData.description || null,
        business_type_ids: businessTypeIds,
      });
      setShowModal(false);
      setFormData({ title: '', customer_id: '', business_type: '', business_subtype: '', description: '' });
      fetchOrders();
    } catch (e) {
      alert(e.message);
    }
  };

  // 级联选择逻辑：一级大类 → 二级业务类型 → 三级具体业务(=模板)
  const categories = useMemo(() => bizTypes.filter(b => b.parent_id === null), [bizTypes]);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [availableTemplates, setAvailableTemplates] = useState([]);
  
  const subTypesForCategory = useMemo(() => {
    const cat = bizTypes.find(b => b.code === selectedCategory);
    if (!cat) return [];
    return bizTypes.filter(b => b.parent_id === cat.id);
  }, [bizTypes, selectedCategory]);

  // 加载模板列表(=三级业务项)
  const loadTemplatesForType = async (typeCode) => {
    const bt = bizTypes.find(b => b.code === typeCode);
    if (!bt) { setAvailableTemplates([]); return; }
    try { setAvailableTemplates(await api.getFlowTemplates(bt.id)); }
    catch { setAvailableTemplates([]); }
  };

  // 当一级大类改变时，清空二三级
  const handleCategoryChange = (e) => {
    const catCode = e.target.value;
    setSelectedCategory(catCode);
    const cat = bizTypes.find(b => b.code === catCode);
    if (cat) {
      const subs = bizTypes.filter(b => b.parent_id === cat.id);
      const firstCode = subs.length > 0 ? subs[0].code : '';
      setFormData({ ...formData, business_type: firstCode, business_subtype: '' });
      if (firstCode) loadTemplatesForType(firstCode);
      else setAvailableTemplates([]);
    }
  };

  // 当二级业务类型改变时，加载三级并清空选择
  const handleSubTypeChange = (e) => {
    setFormData({ ...formData, business_type: e.target.value, business_subtype: '' });
    loadTemplatesForType(e.target.value);
  };

  return (
    <>
      <header className="page-header">
        <h2>业务单管理</h2>
        <button className="btn btn-primary" onClick={openModal}>+ 新建业务单</button>
      </header>

      <div className="page-body">
        {loading ? (
          <div className="loading"><div className="spinner"></div> 加载中...</div>
        ) : orders.length === 0 ? (
          <div className="empty-state">
            <div className="icon">📄</div>
            <p>暂无业务单数据</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>单号</th>
                  <th>业务标题</th>
                  <th>关联客户</th>
                  <th>一级状态</th>
                  <th>二级状态</th>
                  <th>执行人</th>
                  <th>更新时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {orders.map(o => (
                  <tr key={o.id}>
                    <td style={{ fontFamily: 'monospace' }}>{o.order_no}</td>
                    <td style={{ fontWeight: 500 }}>{o.title}</td>
                    <td>{o.customer_name}</td>
                    <td>
                      <span className={`badge ${statusMap[o.primary_status]}`}>
                        {statusText[o.primary_status] || o.primary_status}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>{secondaryStatusText[o.secondary_status] || o.secondary_status}</td>
                    <td>{o.executor_name || '-'}</td>
                    <td>{new Date(o.updated_at).toLocaleString()}</td>
                    <td>
                      <button 
                        className="btn btn-sm btn-primary" 
                        onClick={() => navigate(`/orders/${o.id}`)}
                      >
                        详情/处理
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-overlay" onMouseDown={() => setShowModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()}>
            <h3>登记新需求 (业务单)</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>业务标题 *</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={formData.title}
                  placeholder="如：法人变更-xx科技"
                  onChange={e => setFormData({...formData, title: e.target.value})}
                  required 
                />
              </div>
              <div className="form-group">
                <label>关联客户 *</label>
                <select 
                  className="form-select"
                  value={formData.customer_id}
                  onChange={e => setFormData({...formData, customer_id: e.target.value})}
                  required
                >
                  <option value="" disabled>请选择客户</option>
                  {customers.map(c => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              
              <div className="form-row">
                <div className="form-group">
                  <label>业务大类 *</label>
                  <select 
                    className="form-select"
                    value={selectedCategory}
                    onChange={handleCategoryChange}
                    required
                  >
                    <option value="" disabled>请选择大类</option>
                    {categories.map(b => (
                      <option key={b.code} value={b.code}>{b.name}</option>
                    ))}
                  </select>
                </div>
                
                <div className="form-group">
                  <label>业务类型 *</label>
                  <select 
                    className="form-select"
                    value={formData.business_type}
                    onChange={handleSubTypeChange}
                    disabled={subTypesForCategory.length === 0}
                    required
                  >
                    <option value="" disabled>{subTypesForCategory.length > 0 ? '请选择业务类型' : '请先选择大类'}</option>
                    {subTypesForCategory.map(b => (
                      <option key={b.code} value={b.code}>{b.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label>具体业务项目（可选）</label>
                <select 
                  className="form-select"
                  value={formData.business_subtype || ''}
                  onChange={e => setFormData({...formData, business_subtype: e.target.value})}
                  disabled={availableTemplates.length === 0}
                >
                  <option value="">{availableTemplates.length > 0 ? '请选择具体业务（可选）' : '该类型下无具体业务项目'}</option>
                  {availableTemplates.map(t => (
                    <option key={t.id} value={t.name}>{t.name}</option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>需求说明</label>
                <textarea 
                  className="form-textarea" 
                  value={formData.description}
                  onChange={e => setFormData({...formData, description: e.target.value})}
                ></textarea>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>取消</button>
                <button type="submit" className="btn btn-primary">登记立项</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
