import { useState, useEffect, useMemo } from 'react';
import { api } from '../api';

export default function FlowConfig() {
  const [allTypes, setAllTypes] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [domains, setDomains] = useState([]);
  const [loading, setLoading] = useState(true);

  const [selectedCat, setSelectedCat] = useState(null);
  const [selectedSub, setSelectedSub] = useState(null);

  // 弹窗状态
  const [showCatModal, setShowCatModal] = useState(false);
  const [editingCat, setEditingCat] = useState(null);
  const [catForm, setCatForm] = useState({ code: '', name: '', description: '', domain_id: '' });

  const [showTypeModal, setShowTypeModal] = useState(false);
  const [editingType, setEditingType] = useState(null);
  const [typeForm, setTypeForm] = useState({ code: '', name: '', description: '' });

  const [showTmplModal, setShowTmplModal] = useState(false);
  const [editingTmpl, setEditingTmpl] = useState(null);
  const [tmplForm, setTmplForm] = useState({ name: '', description: '', steps: [] });

  const [confirmDelete, setConfirmDelete] = useState(null);

  // 派生
  const categories = useMemo(() => allTypes.filter(t => t.parent_id === null), [allTypes]);
  const subTypes = useMemo(() => selectedCat ? allTypes.filter(t => t.parent_id === selectedCat.id) : [], [allTypes, selectedCat]);

  // 数据加载
  const fetchTypes = async () => {
    try { const r = await api.getBusinessTypes(); setAllTypes(r); return r; }
    catch (e) { console.error(e); return []; }
    finally { setLoading(false); }
  };
  const fetchDomains = async () => {
    try { setDomains(await api.getDomains()); } catch { /* ignore */ }
  };
  const loadTemplates = async (type) => {
    if (!type) { setTemplates([]); return; }
    try { setTemplates(await api.getFlowTemplates(type.id)); } catch { setTemplates([]); }
  };

  useEffect(() => {
    fetchDomains();
    fetchTypes().then(r => { const c = r.filter(t => !t.parent_id); if (c.length) setSelectedCat(c[0]); });
  }, []);

  useEffect(() => {
    if (!selectedCat) { setSelectedSub(null); return; }
    const s = allTypes.filter(t => t.parent_id === selectedCat.id);
    if (s.length) { setSelectedSub(s[0]); loadTemplates(s[0]); }
    else { setSelectedSub(null); setTemplates([]); }
  }, [selectedCat, allTypes]);

  const handleSubSelect = (s) => { setSelectedSub(s); loadTemplates(s); };

  // 一级大类 CRUD
  const openCreateCat = () => { setEditingCat(null); setCatForm({ code: '', name: '', description: '', domain_id: '' }); setShowCatModal(true); };
  const openEditCat = (c) => { setEditingCat(c); setCatForm({ code: c.code, name: c.name, description: c.description || '', domain_id: c.domain_id || '' }); setShowCatModal(true); };
  const handleSaveCat = async (e) => {
    e.preventDefault();
    try {
      if (editingCat) await api.updateBusinessType(editingCat.id, { name: catForm.name, description: catForm.description, domain_id: catForm.domain_id ? Number(catForm.domain_id) : null });
      else await api.createBusinessType({ code: catForm.code, name: catForm.name, description: catForm.description, parent_id: null, domain_id: catForm.domain_id ? Number(catForm.domain_id) : null });
      setShowCatModal(false);
      const r = await fetchTypes();
      if (!editingCat) { const nc = r.filter(t => !t.parent_id).find(c => c.code === catForm.code); if (nc) setSelectedCat(nc); }
    } catch (err) { alert(err.message); }
  };
  const handleDeleteCat = async () => {
    try { await api.deleteBusinessType(confirmDelete.id); setConfirmDelete(null); const r = await fetchTypes(); const c = r.filter(t => !t.parent_id); setSelectedCat(c.length ? c[0] : null); }
    catch (err) { alert(err.message); }
  };

  // 二级业务类型 CRUD
  const openCreateType = () => { setEditingType(null); setTypeForm({ code: '', name: '', description: '' }); setShowTypeModal(true); };
  const openEditType = (t) => { setEditingType(t); setTypeForm({ code: t.code, name: t.name, description: t.description || '' }); setShowTypeModal(true); };
  const handleSaveType = async (e) => {
    e.preventDefault();
    try {
      if (editingType) await api.updateBusinessType(editingType.id, { name: typeForm.name, description: typeForm.description });
      else await api.createBusinessType({ code: typeForm.code, name: typeForm.name, description: typeForm.description, parent_id: selectedCat.id });
      setShowTypeModal(false); await fetchTypes();
    } catch (err) { alert(err.message); }
  };
  const handleDeleteType = async () => {
    try { await api.deleteBusinessType(confirmDelete.id); setConfirmDelete(null); await fetchTypes(); }
    catch (err) { alert(err.message); }
  };

  // 模板(=三级具体业务) CRUD
  const openCreateTmpl = () => { setEditingTmpl(null); setTmplForm({ name: '', description: '', steps: [] }); setShowTmplModal(true); };
  const openEditTmpl = (t) => {
    setEditingTmpl(t);
    setTmplForm({ name: t.name, description: t.description || '', steps: t.steps.map(s => ({ step_no: s.step_no, step_name: s.step_name, description: s.description || '', need_customer_confirm: s.need_customer_confirm })) });
    setShowTmplModal(true);
  };
  const handleAddStep = () => { setTmplForm({ ...tmplForm, steps: [...tmplForm.steps, { step_no: tmplForm.steps.length + 1, step_name: '', description: '', need_customer_confirm: false }] }); };
  const handleStepChange = (i, f, v) => { const s = [...tmplForm.steps]; s[i][f] = v; setTmplForm({ ...tmplForm, steps: s }); };
  const handleRemoveStep = (i) => { setTmplForm({ ...tmplForm, steps: tmplForm.steps.filter((_, idx) => idx !== i).map((s, idx) => ({ ...s, step_no: idx + 1 })) }); };
  const handleSaveTmpl = async (e) => {
    e.preventDefault();
    if (!tmplForm.steps.length) return alert("请至少添加一个流程步骤");
    try {
      if (editingTmpl) await api.updateFlowTemplate(editingTmpl.id, { name: tmplForm.name, description: tmplForm.description, steps: tmplForm.steps });
      else await api.createFlowTemplate({ business_type_id: selectedSub.id, name: tmplForm.name, description: tmplForm.description, steps: tmplForm.steps });
      setShowTmplModal(false); loadTemplates(selectedSub);
    } catch (err) { alert(err.message); }
  };
  const handleDeleteTmpl = async () => {
    try { await api.deleteFlowTemplate(confirmDelete.id); setConfirmDelete(null); loadTemplates(selectedSub); }
    catch (err) { alert(err.message); }
  };

  if (loading) return <div className="loading"><div className="spinner"></div></div>;

  return (
    <>
      <header className="page-header"><h2>流程引擎配置</h2></header>
      <div className="page-body">
        {/* 一级大类选择器 */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '20px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '13px', color: 'var(--text-muted)', marginRight: '4px' }}>一级分类：</span>
          {categories.map(cat => {
            return (
              <div key={cat.id} style={{ display: 'flex', alignItems: 'center', gap: '2px' }}>
                <button className={`btn btn-sm ${selectedCat?.id === cat.id ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setSelectedCat(cat)}>
                  {cat.domain_name && <span style={{ fontSize: '10px', padding: '1px 5px', borderRadius: '4px', background: (cat.domain_color || '#666') + '22', color: cat.domain_color || '#666', fontWeight: 600, marginRight: '4px' }}>{cat.domain_icon || ''} {cat.domain_name}</span>}
                  {cat.name}
                </button>
                <span style={{ cursor: 'pointer', fontSize: '11px', opacity: 0.5 }} title="编辑" onClick={() => openEditCat(cat)}>✏️</span>
                <span style={{ cursor: 'pointer', fontSize: '11px', opacity: 0.5 }} title="删除" onClick={() => setConfirmDelete({ type: 'cat', id: cat.id, name: cat.name })}>✕</span>
              </div>
            );
          })}
          <button className="btn btn-sm btn-secondary" onClick={openCreateCat} style={{ borderStyle: 'dashed' }}>+ 添加分类</button>
        </div>

        {/* 主体 */}
        <div style={{ display: 'flex', gap: '20px', height: 'calc(100% - 56px)' }}>
          {/* 左：二级业务类型 */}
          <div className="card" style={{ width: '260px', display: 'flex', flexDirection: 'column', padding: 0, overflow: 'hidden', flexShrink: 0 }}>
            <div style={{ padding: '14px 16px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ fontSize: '14px' }}>{selectedCat ? `${selectedCat.name} 业务` : '业务类型'}</h3>
              {selectedCat && <button className="btn btn-sm btn-secondary" onClick={openCreateType} style={{ padding: '3px 8px', fontSize: '11px' }}>+ 新增</button>}
            </div>
            <div style={{ overflowY: 'auto', flex: 1 }}>
              {subTypes.length === 0 ? (
                <div style={{ padding: '30px 16px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '13px' }}>{selectedCat ? '暂无二级业务类型' : '请先选择一级分类'}</div>
              ) : subTypes.map(t => (
                <div key={t.id} style={{ padding: '10px 14px', borderBottom: '1px solid var(--border)', cursor: 'pointer', background: selectedSub?.id === t.id ? 'var(--accent-light)' : 'transparent', display: 'flex', alignItems: 'center', gap: '6px', transition: 'background 0.15s' }} onClick={() => handleSubSelect(t)}>
                  <span style={{ flex: 1, fontSize: '13px', fontWeight: selectedSub?.id === t.id ? 600 : 400 }}>{t.name}</span>
                  <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>{t.code}</span>
                  <span style={{ cursor: 'pointer', fontSize: '11px', opacity: 0.4 }} title="编辑" onClick={e => { e.stopPropagation(); openEditType(t); }}>✏️</span>
                  <span style={{ cursor: 'pointer', fontSize: '11px', opacity: 0.4 }} title="删除" onClick={e => { e.stopPropagation(); setConfirmDelete({ type: 'subType', id: t.id, name: t.name }); }}>🗑️</span>
                </div>
              ))}
            </div>
          </div>

          {/* 右：具体业务项目（模板=三级） */}
          <div className="card" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
            {selectedSub ? (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                  <div>
                    <h3 style={{ fontSize: '17px', color: 'var(--accent)' }}>{selectedSub.name} — 具体业务项目</h3>
                    <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>每个业务项目即三级分类，包含该业务的完整办理流程步骤</p>
                  </div>
                  <button className="btn btn-success" onClick={openCreateTmpl}>+ 添加业务项目</button>
                </div>
                {templates.length === 0 ? (
                  <div className="empty-state"><div className="icon">📝</div><p>暂无具体业务项目</p></div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    {templates.map(tmpl => (
                      <div key={tmpl.id} style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '16px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div>
                            <h4 style={{ fontSize: '14px' }}>📋 {tmpl.name}</h4>
                            <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px' }}>{tmpl.description || ''}</p>
                          </div>
                          <div className="btn-group">
                            <button className="btn btn-sm btn-secondary" onClick={() => openEditTmpl(tmpl)}>编辑</button>
                            <button className="btn btn-sm btn-danger" onClick={() => setConfirmDelete({ type: 'template', id: tmpl.id, name: tmpl.name })}>删除</button>
                          </div>
                        </div>
                        <div style={{ marginTop: '10px', fontSize: '12px', color: 'var(--text-muted)' }}>办理流程（共 {tmpl.steps.length} 步）：</div>
                        <div className="steps-timeline" style={{ marginTop: '8px' }}>
                          {tmpl.steps.map(step => (
                            <div key={step.id} className="step-item">
                              <div className="step-dot">{step.step_no}</div>
                              <div className="step-label" style={{ fontWeight: 500 }}>{step.step_name}</div>
                              {step.need_customer_confirm && <div style={{ fontSize: '10px', color: 'var(--warning)', marginTop: '3px' }}>需客户确认</div>}
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="empty-state"><div className="icon">⚙️</div><p>{selectedCat ? '请在左侧选择一个业务类型' : '请先选择一级分类'}</p></div>
            )}
          </div>
        </div>
      </div>

      {/* 弹窗：一级大类 */}
      {showCatModal && (
        <div className="modal-overlay" onMouseDown={() => setShowCatModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ width: '420px' }}>
            <h3>{editingCat ? '编辑一级分类' : '新增一级分类'}</h3>
            <form onSubmit={handleSaveCat}>
              <div className="form-group"><label>分类名称 *</label><input type="text" className="form-input" value={catForm.name} onChange={e => setCatForm({ ...catForm, name: e.target.value })} required /></div>
              {!editingCat && <div className="form-group"><label>英文标识 (Code) *</label><input type="text" className="form-input" value={catForm.code} placeholder="如 finance" onChange={e => setCatForm({ ...catForm, code: e.target.value })} required /></div>}
              <div className="form-group">
                <label>所属领域</label>
                <select className="form-select" value={catForm.domain_id} onChange={e => setCatForm({ ...catForm, domain_id: e.target.value })}>
                  <option value="">不指定</option>
                  {domains.map(d => (
                    <option key={d.id} value={d.id}>{d.icon || ''} {d.name}</option>
                  ))}
                </select>
                {domains.length === 0 && (
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                    暂无领域数据，请先在系统中创建领域
                  </div>
                )}
              </div>
              <div className="form-group"><label>描述</label><input type="text" className="form-input" value={catForm.description} onChange={e => setCatForm({ ...catForm, description: e.target.value })} /></div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowCatModal(false)}>取消</button>
                <button type="submit" className="btn btn-primary">{editingCat ? '保存' : '创建'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 弹窗：二级业务类型 */}
      {showTypeModal && (
        <div className="modal-overlay" onMouseDown={() => setShowTypeModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ width: '420px' }}>
            <h3>{editingType ? '编辑业务类型' : `在「${selectedCat.name}」下新增业务类型`}</h3>
            <form onSubmit={handleSaveType}>
              <div className="form-group"><label>业务类型名称 *</label><input type="text" className="form-input" value={typeForm.name} onChange={e => setTypeForm({ ...typeForm, name: e.target.value })} required /></div>
              {!editingType && <div className="form-group"><label>英文标识 (Code) *</label><input type="text" className="form-input" value={typeForm.code} placeholder="如 company_change" onChange={e => setTypeForm({ ...typeForm, code: e.target.value })} required /></div>}
              <div className="form-group"><label>描述</label><input type="text" className="form-input" value={typeForm.description} onChange={e => setTypeForm({ ...typeForm, description: e.target.value })} /></div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowTypeModal(false)}>取消</button>
                <button type="submit" className="btn btn-primary">{editingType ? '保存' : '创建'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 弹窗：具体业务项目（模板） */}
      {showTmplModal && (
        <div className="modal-overlay" onMouseDown={() => setShowTmplModal(false)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ width: '620px' }}>
            <h3>{editingTmpl ? `编辑：${editingTmpl.name}` : `为「${selectedSub.name}」添加具体业务项目`}</h3>
            <form onSubmit={handleSaveTmpl}>
              <div className="form-row">
                <div className="form-group"><label>业务项目名称 *</label><input type="text" className="form-input" value={tmplForm.name} placeholder="如：法人变更" onChange={e => setTmplForm({ ...tmplForm, name: e.target.value })} required /></div>
                <div className="form-group"><label>说明</label><input type="text" className="form-input" value={tmplForm.description} onChange={e => setTmplForm({ ...tmplForm, description: e.target.value })} /></div>
              </div>
              <div style={{ marginTop: '16px', marginBottom: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h4 style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>办理流程步骤 <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>（即"流程执行中 n/m"）</span></h4>
                <button type="button" className="btn btn-sm btn-secondary" onClick={handleAddStep}>+ 添加步骤</button>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '300px', overflowY: 'auto' }}>
                {tmplForm.steps.map((step, i) => (
                  <div key={i} style={{ display: 'flex', gap: '8px', alignItems: 'flex-start', background: 'var(--bg-input)', padding: '10px', borderRadius: 'var(--radius-sm)' }}>
                    <div style={{ width: '24px', height: '24px', background: 'var(--accent)', color: '#fff', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '11px', fontWeight: 700, flexShrink: 0, marginTop: '5px' }}>{step.step_no}</div>
                    <div style={{ flex: 1 }}>
                      <input type="text" className="form-input" style={{ marginBottom: '5px' }} placeholder="步骤名称" value={step.step_name} onChange={e => handleStepChange(i, 'step_name', e.target.value)} required />
                      <input type="text" className="form-input" placeholder="操作指引（可选）" value={step.description} onChange={e => handleStepChange(i, 'description', e.target.value)} />
                      <label style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '5px', fontSize: '12px', cursor: 'pointer' }}>
                        <input type="checkbox" checked={step.need_customer_confirm} onChange={e => handleStepChange(i, 'need_customer_confirm', e.target.checked)} /> 完成后需客户确认
                      </label>
                    </div>
                    <button type="button" onClick={() => handleRemoveStep(i)} style={{ background: 'transparent', border: 'none', color: 'var(--danger)', cursor: 'pointer', fontSize: '14px' }}>✕</button>
                  </div>
                ))}
                {!tmplForm.steps.length && <div style={{ textAlign: 'center', padding: '20px', color: 'var(--text-muted)', border: '1px dashed var(--border)', borderRadius: 'var(--radius-sm)' }}>点击"+ 添加步骤"定义办理流程</div>}
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowTmplModal(false)}>取消</button>
                <button type="submit" className="btn btn-success">{editingTmpl ? '保存修改' : '创建'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 确认删除 */}
      {confirmDelete && (
        <div className="modal-overlay" onMouseDown={() => setConfirmDelete(null)}>
          <div className="modal" onMouseDown={e => e.stopPropagation()} style={{ width: '400px' }}>
            <h3 style={{ color: 'var(--danger)' }}>确认删除</h3>
            <p style={{ margin: '16px 0', color: 'var(--text-secondary)' }}>
              确定要删除 <strong style={{ color: 'var(--text-primary)' }}>「{confirmDelete.name}」</strong> 吗？
              {confirmDelete.type === 'cat' && '（其下所有内容也会一并删除）'}
            </p>
            <div className="modal-actions">
              <button className="btn btn-secondary" onClick={() => setConfirmDelete(null)}>取消</button>
              <button className="btn btn-danger" onClick={
                confirmDelete.type === 'cat' ? handleDeleteCat :
                confirmDelete.type === 'subType' ? handleDeleteType :
                handleDeleteTmpl
              }>确认删除</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
