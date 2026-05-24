## ADDED Requirements

### Requirement: 统一表命名规范
系统 SHALL 使用以下表名作为数据库的唯一基准：`users`、`user_roles`、`permissions`、`customers`、`customer_contacts`、`customer_companies`、`customer_shareholders`、`business_types`、`cases`、`case_business_types`、`case_materials`、`contracts`、`workflow_templates`、`workflow_template_steps`、`case_workflows`、`case_workflow_steps`、`case_status_logs`、`escalations`、`knowledge_articles`、`notifications`。

#### Scenario: 核心实体使用 case 命名
- **WHEN** 系统引用业务案例的数据库表
- **THEN** 表名 SHALL 为 `cases`，不得使用 `orders`、`business_orders` 等变体

#### Scenario: 关联表统一前缀
- **WHEN** 存在与案例相关的子表
- **THEN** 表名 SHALL 以 `case_` 开头（如 `case_materials`、`case_workflows`、`case_status_logs`）

---

### Requirement: 时间字段统一格式
所有时间字段 SHALL 使用 ISO8601 字符串格式（TEXT 类型），便于 SQLite 存储和 Python 处理。

#### Scenario: 创建记录时的时间格式
- **WHEN** 系统创建任意记录的 `created_at` 字段
- **THEN** 值 SHALL 为 ISO8601 格式字符串（如 `2026-05-23T10:30:00+08:00`）

---

### Requirement: 主键使用自增整数
所有表的主键 SHALL 使用 `INTEGER PRIMARY KEY AUTOINCREMENT`。

#### Scenario: 新建任意记录
- **WHEN** 向任何表插入新记录
- **THEN** 主键 `id` SHALL 自动递增，无需手动指定

---

### Requirement: 客户-公司-股东三层数据模型
系统 SHALL 采用 `customers`(客户) → `customer_companies`(公司) → `customer_shareholders`(股东) 的三层关系结构。

#### Scenario: 一个客户关联多家公司
- **WHEN** 一个客户名下有多家需要办理变更的公司
- **THEN** 系统 SHALL 允许为该客户创建多条 `customer_companies` 记录

#### Scenario: 一家公司关联多名股东
- **WHEN** 一家公司有多名自然人或企业股东
- **THEN** 系统 SHALL 允许为该公司创建多条 `customer_shareholders` 记录

---

### Requirement: 案例与业务类型多对多关联
系统 SHALL 通过 `case_business_types` 关联表实现案例与业务类型的多对多关系。

#### Scenario: 一个案例同时涉及法人变更和股权变更
- **WHEN** 用户创建一个案例并选择多个二级业务类型
- **THEN** 系统 SHALL 在 `case_business_types` 表中插入多条关联记录

---

### Requirement: 合同金额单一数据源
合同金额信息 SHALL 仅存储在 `contracts` 表中，`cases` 表不得冗余存储金额字段。

#### Scenario: 查询案例的合同金额
- **WHEN** 系统需要展示案例的合同金额
- **THEN** SHALL 通过 `contracts` 表 JOIN 获取，而非从 `cases` 表直接读取

---

### Requirement: 状态日志双维度记录
`case_status_logs` 表 SHALL 同时记录一级状态和二级状态的变更，包含 `from_primary`、`from_secondary`、`to_primary`、`to_secondary` 四个字段。

#### Scenario: 案例从意向阶段推进到办理阶段
- **WHEN** 案例状态从"意向阶段-待签约付款"变更为"办理阶段-已立项"
- **THEN** 状态日志 SHALL 记录 `from_primary=意向阶段, from_secondary=待签约付款, to_primary=办理阶段, to_secondary=已立项`

---

### Requirement: 通知表预留
系统 SHALL 包含 `notifications` 表，记录系统内通知，包含接收人、关联案例、通知类型、标题、内容、已读状态。

#### Scenario: 状态变更生成通知
- **WHEN** 案例状态发生变更
- **THEN** 系统 SHALL 为相关角色的用户创建通知记录
