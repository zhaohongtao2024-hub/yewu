## Context

流程协同系统已完成第一轮原型开发，后端 8 个 API 模块 + 6 个 ORM Model 已可运行，前端 Vite + React 框架搭建完毕。但需求文档与代码实现之间存在大量偏差（详见 proposal.md 偏差分析表），需要在继续开发前做一次系统性的设计对齐。

### 现有代码结构
```
flow-collab-system/
├── app/
│   ├── api/        # 8 个路由模块: auth, users, customers, orders, flow_config, flow_engine, escalations, knowledge
│   ├── core/       # config, database, deps(认证), security(JWT)
│   ├── models/     # 6 个 ORM: user, customer, order, flow, escalation, knowledge
│   ├── schemas/    # Pydantic schemas
│   └── services/   # 业务逻辑层（待确认）
├── web/            # Vite + React 前端
└── flow_collab.db  # SQLite 数据库
```

### 约束
- 原型阶段，数据量有限，可接受数据库重建
- 保持 Python + FastAPI + SQLAlchemy 技术栈不变
- SQLite 原型阶段，后续可迁移 PostgreSQL

---

## Goals / Non-Goals

**Goals:**
1. 统一核心实体命名，消除需求文档与代码之间的概念混乱
2. 完善客户-公司-股东的数据模型，满足公司变更业务的实际需求
3. 修复状态日志的维度缺失，保证完整的操作审计
4. 清理合同金额冗余存储，明确数据主体
5. 输出完整的数据库表结构定义（作为后续开发的唯一基准）
6. 规划缺失的核心功能模块（客户门户、通知、超时预警等）

**Non-Goals:**
- 本次不涉及前端 UI 重构（仅规划数据模型和 API）
- 不涉及 AI/知识库功能的深度设计（保留现有 knowledge_articles 表即可）
- 不涉及性能优化或生产部署方案
- 不涉及多租户、多组织架构设计

---

## Decisions

### D1: 核心实体命名 — 采用 `case`（案例）

**决策**: 全局使用 `case` 命名，弃用 `order`。

**理由**:
- `case`（案例）更贴合"公司变更"这类项目性质的业务，每个案例是一个独立的变更项目
- `order`（订单）偏向交易/电商思维，与业务场景不匹配
- 需求文档全程使用 `case` 概念，保持一致性降低沟通成本

**影响**:
| 现有(代码) | 变更为(统一) |
|---|---|
| `business_orders` | `cases` |
| `order_materials` | `case_materials` |
| `order_contracts` | `contracts` |
| `biz_order_types` | 删除（改为 FK） |
| `flow_instances` | `case_workflows` |
| `flow_instance_steps` | `case_workflow_steps` |
| `status_logs` | `case_status_logs` |
| API: `/orders/*` | `/cases/*` |

**与现有代码差异**: 🔴 全部 ORM Model 和 API Router 需重命名

---

### D2: 客户-公司-股东 关系模型 — 三层结构

**决策**: 采用 `customers` → `customer_companies` → `customer_shareholders` 三层结构。

```
┌──────────────┐
│  customers   │  客户（自然人联系人）
│  个人信息     │
│  联系方式     │
└──────┬───────┘
       │ 1:N
       ▼
┌──────────────────┐
│customer_companies │  公司（企业主体）
│  工商信息         │
│  法人信息         │
│  证照影像         │
└──────┬───────────┘
       │ 1:N
       ▼
┌──────────────────────┐
│customer_shareholders  │  股东
│  持股比例              │
│  职务标识              │
│  身份证照片            │
└──────────────────────┘
```

**理由**:
- 代码中的 `customer_companies` 一对多设计比需求文档的扁平设计更合理
- 一个客户（联系人/老板）确实可能有多家公司
- 股东信息挂在公司下面而非客户下面，更符合工商逻辑
- 保留代码中 `customer_contacts` 联系人表的设计

**与需求文档差异**: 需求文档把工商信息和股东都放在 customers 表，这里拆分到 companies 和 shareholders

**与现有代码差异**: 
- `customer_companies` 表已存在 ✅，需补全法人详细字段
- `customer_shareholders` 表需新建
- `customers` 表中的 `tax_number`/`legal_person`/`id_card_number`/`business_license_no`/`equity_info` 字段需迁移或删除

---

### D3: 业务类型关系 — 保持多对多，但简化

**决策**: 保持代码中的多对多关联（一个案例可关联多个业务类型），但清理旧字段。

**理由**:
- 实际业务中，一个客户一次可能同时需要法人变更 + 股权变更
- 拆成两个独立案例会导致重复录入客户信息和公司信息
- 多对多关联更灵活，代码已有实现

**调整**:
- 删除 `cases` 表中的 `business_type`（旧TEXT字段）和 `business_subtype`（旧TEXT字段）
- 保留 `case_business_types` 关联表（原 `biz_order_types`，重命名）
- 流程模板绑定在二级业务类型上不变

**与需求文档差异**: 需求文档是一对一 FK，这里改为多对多

---

### D4: 合同金额 — 单一数据源

**决策**: 金额信息只存在 `contracts` 表中，`cases` 表不存储金额字段。

**理由**:
- 冗余存储容易不一致
- 需要展示金额时通过 JOIN 或 relationship 获取
- 一案一合同的约束不变（`contracts.case_id` UNIQUE）

**与现有代码差异**: 删除 `business_orders` 表中的 `contract_amount` 和 `paid_amount` 字段

---

### D5: 状态日志 — 双维度记录

**决策**: `case_status_logs` 表记录四个状态字段。

```python
class CaseStatusLog(Base):
    from_primary: str     # 变更前一级状态
    from_secondary: str   # 变更前二级状态
    to_primary: str       # 变更后一级状态
    to_secondary: str     # 变更后二级状态
    action: str           # 触发动作
    operator_id: int      # 操作人
    note: str             # 备注
```

**理由**: 一级状态和二级状态是独立维度，都需要可追溯。单维度日志无法回溯完整的状态变迁链。

**与现有代码差异**: 现有 `status_logs` 只有 `from_status`/`to_status` 两个字段

---

### D6: 升级处理 — 增加恢复流程能力

**决策**: 升级处理增加 `恢复流程` 操作，支持管理者解决卡点后将案例恢复到中断前的状态。

**现有代码缺失**:
- 升级处理表有 `interrupted_status` 字段 ✅
- 但缺少"恢复流程"的 API 端点
- 缺少恢复后状态回写的逻辑

---

### D7: 通知与超时（本期规划，延后实现）

**决策**: 本期只设计数据模型和接口规范，不实现推送通道。

通知场景：
| 事件 | 通知对象 | 优先级 |
|---|---|---|
| 案例状态变更 | 相关角色 | 普通 |
| 新任务分配 | 执行人 | 高 |
| 升级处理发起 | 管理者 | 紧急 |
| 客户确认请求 | 客户 | 高 |
| 超时预警 | 管理者+责任人 | 紧急 |

超时规则：
- 每个流程步骤可配置预期完成时限
- 超时后自动生成预警通知
- 本期仅预留字段（`workflow_template_steps.expected_hours`），不实现定时任务

---

## 数据库表结构定义（完整版）

### 表总览

| # | 表名 | 说明 | 与现有代码对比 |
|---|---|---|---|
| 1 | `users` | 系统用户 | 微调字段名 |
| 2 | `user_roles` | 用户角色关联 | 基本不变 |
| 3 | `permissions` | 权限配置 | 保留代码新增 |
| 4 | `customers` | 客户（联系人/自然人） | 🔴 精简，工商信息移走 |
| 5 | `customer_contacts` | 客户联系人 | 保留代码新增 |
| 6 | `customer_companies` | 客户关联公司 | 🔴 补全字段 |
| 7 | `customer_shareholders` | 公司股东 | 🔴 新增 |
| 8 | `business_types` | 业务类型 | 基本不变 |
| 9 | `cases` | 业务案例（核心主表） | 🔴 重命名+精简 |
| 10 | `case_business_types` | 案例-业务类型关联 | 🟡 重命名 |
| 11 | `case_materials` | 案例资料记录 | 🟡 重命名 |
| 12 | `contracts` | 签约付款记录 | 🟡 重命名 |
| 13 | `workflow_templates` | 流程模板 | 🟡 重命名 |
| 14 | `workflow_template_steps` | 流程模板步骤 | 🟡 增加字段 |
| 15 | `case_workflows` | 案例流程实例 | 🔴 重命名 |
| 16 | `case_workflow_steps` | 案例流程步骤实例 | 🔴 重命名+补字段 |
| 17 | `case_status_logs` | 状态流转日志 | 🔴 重命名+补维度 |
| 18 | `escalations` | 升级处理记录 | 🟡 补充字段 |
| 19 | `knowledge_articles` | 知识库条目 | 保留不变 |
| 20 | `notifications` | 通知记录（新增） | 🔴 新增 |

---

### users — 用户表

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | 用户ID | — |
| username | TEXT | UNIQUE, NOT NULL | 登录账号 | — |
| password_hash | TEXT | NOT NULL | 密码哈希 | 原 `hashed_password`，统一命名 |
| display_name | TEXT | NOT NULL | 显示名称 | 原 `real_name`，统一命名 |
| phone | TEXT | NULLABLE | 手机号 | — |
| email | TEXT | NULLABLE | 邮箱 | 新增 |
| is_active | INTEGER | DEFAULT 1 | 是否启用 | — |
| created_at | TEXT | NOT NULL | 创建时间(ISO8601) | — |
| updated_at | TEXT | NOT NULL | 更新时间 | — |

---

### customers — 客户表（精简版）

> 定位：客户=联系人/自然人，公司信息移至 customer_companies

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | 客户ID | — |
| user_id | INTEGER | FK → users.id, NULLABLE, UNIQUE | 关联系统账号 | — |
| name | TEXT | NOT NULL | 客户姓名 | — |
| phone | TEXT | NULLABLE | 主联系电话 | — |
| email | TEXT | NULLABLE | 联系邮箱 | — |
| wechat | TEXT | NULLABLE | 微信号 | 新增 |
| address | TEXT | NULLABLE | 地址 | — |
| note | TEXT | NULLABLE | 备注 | 原 `remark` |
| salesperson_id | INTEGER | FK → users.id, NOT NULL | 归属业务员 | — |
| is_active | INTEGER | DEFAULT 1 | 是否启用 | — |
| created_at | TEXT | NOT NULL | 创建时间 | — |
| updated_at | TEXT | NOT NULL | 更新时间 | — |

**删除字段**: `company`(移至companies)、`tax_number`(移至companies)、`legal_person`(移至companies)、`id_card_number`(移至companies)、`business_license_no`(移至companies)、`equity_info`(移至shareholders)

---

### customer_companies — 客户关联公司表

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | 公司ID | — |
| customer_id | INTEGER | FK → customers.id, NOT NULL | 所属客户 | — |
| company_name | TEXT | NOT NULL | 公司名称 | — |
| unified_credit_code | TEXT | NULLABLE | 统一社会信用代码(18位) | — |
| registered_address | TEXT | NULLABLE | 注册地址 | — |
| registered_capital | TEXT | NULLABLE | 注册资本 | — |
| business_scope | TEXT | NULLABLE | 经营范围 | — |
| business_license_img | TEXT | NULLABLE | 营业执照照片路径 | — |
| business_license_expiry | TEXT | NULLABLE | 营业执照有效期 | 新增 |
| legal_person_name | TEXT | NULLABLE | 法人代表姓名 | — |
| legal_person_id_no | TEXT | NULLABLE | 法人身份证号 | 新增 |
| legal_person_id_img_front | TEXT | NULLABLE | 法人身份证正面照片路径 | 新增 |
| legal_person_id_img_back | TEXT | NULLABLE | 法人身份证背面照片路径 | 新增 |
| legal_person_id_expiry | TEXT | NULLABLE | 法人身份证有效期 | 新增 |
| legal_person_phone | TEXT | NULLABLE | 法人联系电话 | 新增 |
| is_active | INTEGER | DEFAULT 1 | 是否启用 | — |
| created_at | TEXT | NOT NULL | 创建时间 | — |
| updated_at | TEXT | NOT NULL | 更新时间 | — |

---

### customer_shareholders — 公司股东表（新增）

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | 股东ID |
| company_id | INTEGER | FK → customer_companies.id, NOT NULL | 所属公司 |
| shareholder_type | TEXT | NOT NULL, DEFAULT 'natural' | natural(自然人) / company(企业股东) |
| name | TEXT | NOT NULL | 股东姓名/企业名称 |
| id_no | TEXT | NULLABLE | 身份证号 / 统一社会信用代码 |
| id_img_front | TEXT | NULLABLE | 身份证正面照片路径 |
| id_img_back | TEXT | NULLABLE | 身份证背面照片路径 |
| id_expiry | TEXT | NULLABLE | 身份证有效期 |
| phone | TEXT | NULLABLE | 联系电话 |
| email | TEXT | NULLABLE | 联系邮箱 |
| shareholding_ratio | REAL | NULLABLE | 持股比例(如51.0=51%) |
| is_legal_person | INTEGER | DEFAULT 0 | 是否为法人代表 |
| is_supervisor | INTEGER | DEFAULT 0 | 是否为监事 |
| is_executive_director | INTEGER | DEFAULT 0 | 是否为执行董事 |
| sort_order | INTEGER | DEFAULT 0 | 排序 |
| note | TEXT | NULLABLE | 备注 |
| created_at | TEXT | NOT NULL | 创建时间 |
| updated_at | TEXT | NOT NULL | 更新时间 |

---

### cases — 业务案例表（核心主表）

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | 案例ID | — |
| case_no | TEXT | UNIQUE, NOT NULL | 案例编号(C202605220001) | 原 `order_no` |
| title | TEXT | NOT NULL | 案例标题 | — |
| description | TEXT | NULLABLE | 详细需求描述 | — |
| company_id | INTEGER | FK → customer_companies.id, NULLABLE | 关联公司 | — |
| is_new_company | INTEGER | DEFAULT 0 | 是否新公司 | — |
| primary_status | TEXT | NOT NULL | 一级状态(Enum) | — |
| secondary_status | TEXT | NOT NULL | 二级状态(Enum) | — |
| customer_id | INTEGER | FK → customers.id, NOT NULL | 客户ID | — |
| salesperson_id | INTEGER | FK → users.id, NOT NULL | 负责业务员 | — |
| executor_id | INTEGER | FK → users.id, NULLABLE | 负责执行人 | — |
| is_escalated | INTEGER | DEFAULT 0 | 是否处于升级处理 | 新增(需求有，代码无) |
| due_date | TEXT | NULLABLE | 预计完成日期 | 新增 |
| created_at | TEXT | NOT NULL | 创建时间 | — |
| updated_at | TEXT | NOT NULL | 更新时间 | — |
| closed_at | TEXT | NULLABLE | 完成/关闭时间 | 新增 |

**删除字段**: `business_type`(旧TEXT)、`business_subtype`(旧TEXT)、`contract_amount`(移至contracts)、`paid_amount`(移至contracts)

---

### case_business_types — 案例-业务类型关联表

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | | — |
| case_id | INTEGER | FK → cases.id, CASCADE | 案例ID | 原 `order_id` |
| business_type_id | INTEGER | FK → business_types.id | 业务类型ID | — |

---

### case_status_logs — 状态流转记录表

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | | — |
| case_id | INTEGER | FK → cases.id, NOT NULL | 关联案例 | 原 `order_id` |
| from_primary | TEXT | NULLABLE | 变更前一级状态 | 🔴 新增维度 |
| from_secondary | TEXT | NULLABLE | 变更前二级状态 | 原 `from_status` |
| to_primary | TEXT | NOT NULL | 变更后一级状态 | 🔴 新增维度 |
| to_secondary | TEXT | NOT NULL | 变更后二级状态 | 原 `to_status` |
| action | TEXT | NOT NULL | 触发动作 | — |
| operator_id | INTEGER | FK → users.id, NOT NULL | 操作人 | — |
| note | TEXT | NULLABLE | 备注 | 原 `remark` |
| created_at | TEXT | NOT NULL | 操作时间 | — |

---

### case_workflow_steps — 案例流程步骤实例表

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | | — |
| case_workflow_id | INTEGER | FK → case_workflows.id, CASCADE | 关联流程实例 | 原 `instance_id` |
| template_step_id | INTEGER | FK → workflow_template_steps.id | 模板步骤 | — |
| step_no | INTEGER | NOT NULL | 步骤序号 | 原 `step_order` |
| step_name | TEXT | NOT NULL | 步骤名称 | — |
| status | TEXT | DEFAULT '待执行' | 待执行/执行中/待客户确认/已完成/已退回 | 枚举值中文化 |
| executor_id | INTEGER | FK → users.id, NULLABLE | 本步骤执行人 | 原 `operator_id` |
| result | TEXT | NULLABLE | 步骤执行结果 | — |
| customer_confirmed | INTEGER | NULLABLE | 客户是否确认(NULL/0/1) | 新增 |
| customer_feedback | TEXT | NULLABLE | 客户确认意见 | 新增 |
| started_at | TEXT | NULLABLE | 开始时间 | — |
| submitted_at | TEXT | NULLABLE | 提交时间 | 原 `completed_at` |
| confirmed_at | TEXT | NULLABLE | 客户确认时间 | 新增 |

---

### workflow_template_steps — 流程模板步骤表（增加字段）

| 字段 | 类型 | 约束 | 说明 | 变更 |
|---|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | | — |
| template_id | INTEGER | FK → workflow_templates.id, CASCADE | 所属模板 | — |
| step_no | INTEGER | NOT NULL | 步骤序号 | 原 `step_order` |
| step_name | TEXT | NOT NULL | 步骤名称 | 原 `name` |
| description | TEXT | NULLABLE | 步骤说明 | — |
| need_customer_confirm | INTEGER | DEFAULT 0 | 是否需要客户确认 | — |
| required_materials | TEXT | NULLABLE | 需要的资料说明 | 新增 |
| expected_hours | INTEGER | NULLABLE | 预期完成时限(小时) | 新增(超时预警预留) |

---

### notifications — 通知记录表（新增）

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | |
| user_id | INTEGER | FK → users.id, NOT NULL | 接收人 |
| case_id | INTEGER | FK → cases.id, NULLABLE | 关联案例 |
| type | TEXT | NOT NULL | 通知类型(status_change/task_assign/escalation/timeout/confirm_request) |
| title | TEXT | NOT NULL | 通知标题 |
| content | TEXT | NULLABLE | 通知内容 |
| is_read | INTEGER | DEFAULT 0 | 是否已读 |
| created_at | TEXT | NOT NULL | 创建时间 |

---

## ER 关系图（更新版）

```
users ─────────────────────────────────────────────────────────┐
  │                                                             │
  ├── user_roles (role enum)                                    │
  ├── permissions (role + resource + action + scope)            │
  │                                                             │
  └── customers ────┐                                           │
       │            │                                           │
       │  customer_contacts (1:N)                               │
       │                                                        │
       └── customer_companies ──── customer_shareholders        │
                │                                               │
          cases (核心主表) ─────────────────────────────────────┤
                │                                               │
                ├── case_business_types ── business_types        │
                ├── case_materials                              │
                ├── contracts                                   │
                ├── case_status_logs                            │
                ├── escalations                                 │
                ├── notifications                               │
                └── case_workflows ──── workflow_templates      │
                         │                    │                 │
                         └── case_workflow_steps                │
                                              │                 │
                              workflow_template_steps           │
```

---

## Risks / Trade-offs

### R1: 全面重命名的重构代价
- **风险**: 重命名涉及所有 ORM Model、API Router、Schema、前端调用
- **缓解**: 原型阶段，数据量有限，全面重建比增量迁移更安全高效

### R2: 多对多业务类型增加查询复杂度
- **风险**: 比一对一 FK 多一次 JOIN
- **缓解**: 原型阶段性能不是瓶颈，灵活性优先

### R3: 客户-公司-股东三层结构增加录入复杂度
- **风险**: 前端表单层级更深
- **缓解**: UI 上做成分步录入或折叠面板，降低视觉复杂度

### R4: 通知表数据膨胀
- **风险**: 每次状态变更都可能产生多条通知
- **缓解**: 定期清理已读通知，或加入过期时间字段

---

## Migration Plan

### 阶段一：数据库重建
1. 备份现有 `flow_collab.db`
2. 删除旧数据库
3. 根据新表结构定义创建 SQLAlchemy ORM Model
4. 通过 `Base.metadata.create_all()` 自动建表
5. 插入初始数据（角色、业务类型、管理员账号）

### 阶段二：后端代码重构
1. 重命名所有 ORM Model
2. 更新所有 Pydantic Schema
3. 重构 API Router（路径 + 业务逻辑）
4. 更新认证和权限依赖

### 阶段三：前端适配
1. 更新 API 调用路径
2. 更新数据字段映射
3. 新增缺失功能的页面

### 回滚策略
- 保留旧数据库备份
- 代码通过 Git 分支管理，可随时回滚

---

## 已确认决策

### D8: 客户账号自动创建（原 Q1）

**决策**: 客户不独立注册。业务员创建客户时，系统自动用客户手机号作为登录账号，手机号后六位作为初始密码。

**实现要点**:
- 创建客户时，若 `phone` 不为空，自动创建 `users` 记录
- `username` = 客户手机号
- `password_hash` = hash(手机号后六位)
- 自动分配 `customer` 角色
- `customers.user_id` 指向新创建的用户
- 客户首次登录后应提示修改密码（前端逻辑，本期可选）

---

### D9: 一案一公司（原 Q2）

**决策**: 确认 `cases.company_id` 为一对一 FK，一个案例仅关联一家公司，不支持跨公司。如果同一客户的不同公司需要变更，应创建多个案例。

---

### D10: 部署方案 — 本地开发，上线迁云（原 Q4）

**决策**: 开发阶段全部在本地 Mac mini 运行（前端+后端+数据库+文件），上线时整体迁移到云服务器（已有域名）。

**本地开发阶段**:
- 文件存储：本地 `uploads/` 目录
- 数据库：本地 SQLite 文件
- 后端：`uvicorn` 本地运行
- 前端：`npm run dev` 本地运行

**上线迁移**:
- 代码 + SQLite 数据库 + uploads 目录整体上传到云服务器
- Nginx 反向代理前端 + 后端 API
- 域名解析到云服务器 IP
- 后续如数据量增大可将 SQLite 迁移为 PostgreSQL

**实现要点**:
- 数据库中存储文件的相对路径（如 `materials/case_123/营业执照.jpg`），不用绝对路径
- 上传根目录通过 `config.py` 的 `UPLOAD_DIR` 配置，迁移时改一下路径即可
- API 基础路径通过环境变量控制，开发/生产切换方便

---

### D11: 流程模板 — 本期线性序列，不支持条件分支（原 Q3）

**决策**: 本期流程模板保持严格的线性序列（step 1 → 2 → ... → m），不支持条件分支。后期如有需要再扩展。

**预留方向**: 后续可通过增加 `step_type`（normal/condition）和 `condition_rules` 字段来实现分支逻辑，不影响当前表结构。
