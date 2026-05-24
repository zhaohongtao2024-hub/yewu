export const BASE_URL = '/api';

async function fetchAPI(endpoint, options = {}) {
  const token = localStorage.getItem('token');
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errDetail = 'Request failed';
    try {
      const errData = await response.json();
      if (Array.isArray(errData.detail)) {
        // FastAPI 422 校验错误: detail 是 [{loc, msg, type}, ...]
        errDetail = errData.detail.map(e => e.msg).join('; ');
      } else if (typeof errData.detail === 'string') {
        errDetail = errData.detail;
      } else if (errData.detail) {
        errDetail = JSON.stringify(errData.detail);
      }
    } catch (e) {
      // Ignore
    }
    throw new Error(errDetail);
  }

  // Handle 204 No Content
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  // Auth
  login: async (username, password) => {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);

    const response = await fetch(`${BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: params,
    });
    if (!response.ok) {
      const errData = await response.json();
      throw new Error(errData.detail || 'Login failed');
    }
    return response.json();
  },
  getMe: () => fetchAPI('/auth/me'),

  // Customers
  getCustomers: () => fetchAPI('/customers'),
  getCustomer: (id) => fetchAPI(`/customers/${id}`),
  createCustomer: (data) => fetchAPI('/customers', { method: 'POST', body: JSON.stringify(data) }),
  updateCustomer: (id, data) => fetchAPI(`/customers/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteCustomer: (id) => fetchAPI(`/customers/${id}`, { method: 'DELETE' }),
  getCompanies: (customerId) => fetchAPI(`/customers/${customerId}/companies`),
  addCompany: (customerId, data) => fetchAPI(`/customers/${customerId}/companies`, { method: 'POST', body: JSON.stringify(data) }),
  updateCompany: (companyId, data) => fetchAPI(`/customers/companies/${companyId}`, { method: 'PUT', body: JSON.stringify(data) }),
  addShareholder: (companyId, data) => fetchAPI(`/customers/companies/${companyId}/shareholders`, { method: 'POST', body: JSON.stringify(data) }),

  // Users
  getUsers: () => fetchAPI('/users'),
  getUser: (id) => fetchAPI(`/users/${id}`),
  createUser: (data) => fetchAPI('/users', { method: 'POST', body: JSON.stringify(data) }),
  updateUser: (id, data) => fetchAPI(`/users/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  assignRoles: (id, roles) => fetchAPI(`/users/${id}/roles`, { method: 'PUT', body: JSON.stringify({ roles }) }),
  getSalespersons: () => fetchAPI('/users/salespersons'),
  getExecutors: () => fetchAPI('/users/executors'),

  // Cases (原 Orders)
  getOrders: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return fetchAPI(`/cases${q ? '?' + q : ''}`);
  },
  getOrder: (id) => fetchAPI(`/cases/${id}`),
  createOrder: (data) => fetchAPI('/cases', { method: 'POST', body: JSON.stringify(data) }),
  updateOrder: (id, data) => fetchAPI(`/cases/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  // 资料 & 合同
  addMaterial: (caseId, data) => fetchAPI(`/cases/${caseId}/materials`, { method: 'POST', body: JSON.stringify(data) }),
  getMaterials: (caseId) => fetchAPI(`/cases/${caseId}/materials`),
  createOrUpdateContract: (caseId, data) => fetchAPI(`/cases/${caseId}/contract`, { method: 'POST', body: JSON.stringify(data) }),
  // 状态变更（通用）
  updateCaseStatus: (caseId, data) => fetchAPI(`/cases/${caseId}/status`, { method: 'POST', body: JSON.stringify(data) }),

  // Flow Config — Domains
  getDomains: () => fetchAPI('/domains'),
  createDomain: (data) => fetchAPI('/domains', { method: 'POST', body: JSON.stringify(data) }),
  updateDomain: (id, data) => fetchAPI(`/domains/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteDomain: (id) => fetchAPI(`/domains/${id}`, { method: 'DELETE' }),

  // Flow Config — Business Types
  getBusinessTypes: () => fetchAPI('/business-types'),
  createBusinessType: (data) => fetchAPI('/business-types', { method: 'POST', body: JSON.stringify(data) }),
  updateBusinessType: (id, data) => fetchAPI(`/business-types/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteBusinessType: (id) => fetchAPI(`/business-types/${id}`, { method: 'DELETE' }),
  getFlowTemplates: (typeId) => fetchAPI(`/workflow-templates?business_type_id=${typeId}`),
  createFlowTemplate: (data) => fetchAPI('/workflow-templates', { method: 'POST', body: JSON.stringify(data) }),
  updateFlowTemplate: (id, data) => fetchAPI(`/workflow-templates/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteFlowTemplate: (id) => fetchAPI(`/workflow-templates/${id}`, { method: 'DELETE' }),

  // Flow Instance (流程引擎)
  getFlowInstance: (caseId) => fetchAPI(`/cases/${caseId}/workflow`),
  startFlow: (caseId, data) => fetchAPI(`/cases/${caseId}/workflow`, { method: 'POST', body: JSON.stringify(data) }),
  submitStep: (caseId, result) => fetchAPI(`/cases/${caseId}/workflow/submit-step`, { method: 'POST', body: JSON.stringify({ result }) }),
  customerConfirm: (caseId, data) => fetchAPI(`/cases/${caseId}/workflow/customer-confirm`, { method: 'POST', body: JSON.stringify(data || {}) }),
  rollbackStep: (caseId, reason) => fetchAPI(`/cases/${caseId}/workflow/rollback-step`, { method: 'POST', body: JSON.stringify({ reason }) }),
  getStatusLog: (caseId) => fetchAPI(`/cases/${caseId}/status-logs`),

  // Escalations
  getEscalations: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return fetchAPI(`/escalations${q ? '?' + q : ''}`);
  },
  escalateOrder: (caseId, reason) => fetchAPI('/escalations', { method: 'POST', body: JSON.stringify({ case_id: caseId, trigger_reason: reason }) }),
  resolveEscalation: (escalationId, data) => fetchAPI(`/escalations/${escalationId}/resolve`, { method: 'POST', body: JSON.stringify(data) }),

  // 企查查 - 公司信息自动抓取
  qccSearch: (name) => fetchAPI(`/qcc/search?name=${encodeURIComponent(name)}`),
  qccDetail: (companyName, detailUrl = null) => {
    let endpoint = `/qcc/detail?company_name=${encodeURIComponent(companyName)}`;
    if (detailUrl) endpoint += `&detail_url=${encodeURIComponent(detailUrl)}`;
    return fetchAPI(endpoint);
  },
};
