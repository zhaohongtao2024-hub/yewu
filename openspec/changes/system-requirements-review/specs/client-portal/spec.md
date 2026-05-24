## ADDED Requirements

### Requirement: 客户门户入口
系统 SHALL 为客户提供独立的门户入口（路由前缀 `/client/`），客户使用业务员为其创建的系统账号登录后，可查看与自己关联的业务进度。

#### Scenario: 客户登录
- **WHEN** 客户使用账号密码登录系统
- **THEN** 系统 SHALL 验证用户身份，确认其拥有 `customer` 角色后，跳转至客户门户首页

#### Scenario: 非客户角色访问客户门户
- **WHEN** 内部员工尝试访问 `/client/` 路径
- **THEN** 系统 SHALL 返回 403 或重定向至内部工作台

---

### Requirement: 我的业务列表
客户 SHALL 可以查看自己名下所有进行中及历史业务案例列表。

#### Scenario: 查看案例列表
- **WHEN** 客户进入"我的业务"页面
- **THEN** 系统 SHALL 返回 `customer_id` 等于当前客户的所有案例，展示案例编号、标题、当前状态、创建时间

#### Scenario: 状态展示直观
- **WHEN** 案例处于"流程执行中(3/5)"
- **THEN** 前端 SHALL 展示步骤进度条，标注"当前第3步/共5步"

---

### Requirement: 业务进度详情
客户 SHALL 可以查看单个案例的详细进度，包含流程步骤条、已完成步骤的结果、当前步骤状态。

#### Scenario: 查看流程进度
- **WHEN** 客户点击某个案例进入详情
- **THEN** 系统 SHALL 返回案例基本信息和流程实例的所有步骤状态

#### Scenario: 查看已完成步骤结果
- **WHEN** 某步骤已完成
- **THEN** 客户 SHALL 可以看到该步骤的执行结果描述和完成时间

---

### Requirement: 客户提交资料
客户 SHALL 可以通过客户门户提交业务所需资料。

#### Scenario: 上传资料
- **WHEN** 客户在案例详情中点击"提交资料"
- **THEN** 系统 SHALL 创建 `case_materials` 记录，`type` 为 `receive`，`sent_by` 为当前客户的用户ID

---

### Requirement: 客户确认结果
客户 SHALL 可以通过客户门户对需要确认的步骤进行确认通过或确认退回。

#### Scenario: 确认通过
- **WHEN** 客户查看待确认的步骤，点击"确认通过"
- **THEN** 系统 SHALL 更新 `case_workflow_steps.customer_confirmed = 1`，触发流程推进

#### Scenario: 确认退回
- **WHEN** 客户对某步骤结果不满意，点击"退回"并填写退回原因
- **THEN** 系统 SHALL 记录 `customer_feedback`，将该步骤状态改为"已退回"

---

### Requirement: 客户资料箱
客户 SHALL 可以在资料箱中查看所有业务中提交和收到的资料汇总。

#### Scenario: 查看资料汇总
- **WHEN** 客户进入"资料箱"页面
- **THEN** 系统 SHALL 返回该客户所有关联案例的 `case_materials` 记录，按时间倒序排列
