## 1. 数据库重建与 ORM Model 重构

> 依赖：无（基础层，所有后续任务依赖此组）

- [x] 1.1 备份现有数据库 `flow_collab.db`，创建新的 ORM Model 文件结构规划
- [x] 1.2 重写 `models/user.py`：统一字段名（`hashed_password` → `password_hash`，`real_name` → `display_name`），增加 `email` 字段，保留 `RoleEnum`、`UserRole`、`Permission` 模型
- [x] 1.3 重写 `models/customer.py`：精简 `Customer` 表（删除工商字段），补全 `CustomerCompany` 表（增加法人详细字段、证照字段），新增 `CustomerShareholder` 模型
- [x] 1.4 重写 `models/case.py`（原 `order.py`）：`BusinessOrder` → `BizCase`（避免与SQLAlchemy内置Case冲突），删除金额冗余字段，删除旧 `business_type`/`business_subtype` TEXT 字段，重命名关联表 `BizOrderType` → `CaseBusinessType`，更新状态枚举（`OrderPrimaryStatus` → `CasePrimaryStatus`）
- [x] 1.5 重写 `models/flow.py`：`FlowTemplate` → `WorkflowTemplate`，`FlowInstance` → `CaseWorkflow`，`FlowInstanceStep` → `CaseWorkflowStep`，步骤增加 `customer_confirmed`/`customer_feedback`/`confirmed_at` 字段，模板步骤增加 `required_materials`/`expected_hours` 字段
- [x] 1.6 重写 `models/escalation.py`：字段名统一（`initiated_by` → `triggered_by`），增加 `handler_opinion` 字段，状态枚举增加 `已恢复` 选项
- [x] 1.7 重写 `models/status_log.py`（原在 flow.py 中）：`StatusLog` → `CaseStatusLog`，扩展为四维度（`from_primary/from_secondary/to_primary/to_secondary`）
- [x] 1.8 新增 `models/notification.py`：创建 `Notification` 模型（user_id, case_id, type, title, content, is_read, created_at）
- [x] 1.9 更新 `main.py` 的模型导入和表创建逻辑，删除旧数据库，重新创建所有表
- [x] 1.10 创建初始化数据脚本 `scripts/init_data.py`：插入角色数据、管理员账号、业务类型初始数据

## 2. Pydantic Schema 重构

> 依赖：1.x（ORM Model 完成后）

- [x] 2.1 重写 `schemas/user.py`：用户创建/更新/输出 Schema，角色分配 Schema
- [x] 2.2 重写 `schemas/customer.py`：客户 CRUD Schema，公司 CRUD Schema，股东 CRUD Schema，联系人 CRUD Schema
- [x] 2.3 重写 `schemas/case.py`（原 `order.py`）：案例创建/更新/详情/列表 Schema，资料记录 Schema，合同 Schema
- [x] 2.4 重写 `schemas/flow.py`：流程模板 Schema，流程实例 Schema，步骤执行 Schema
- [x] 2.5 新增 `schemas/notification.py`：通知列表/未读计数 Schema

## 3. API Router 重构 — 核心模块

> 依赖：2.x（Schema 完成后）

- [x] 3.1 重构 `api/auth.py`：登录接口保持不变，确保使用新字段名
- [x] 3.2 重构 `api/users.py`：用户 CRUD + 角色分配，增加客户角色互斥校验
- [x] 3.3 重构 `api/customers.py`：客户 CRUD（创建时自动创建系统账号：username=手机号，密码=手机号后六位） + 公司子模块 CRUD + 股东子模块 CRUD + 联系人子模块 CRUD
- [x] 3.4 重构 `api/cases.py`（原 `orders.py`）：案例 CRUD，路径从 `/orders` 改为 `/cases`，资料管理子路由，签约付款子路由
- [x] 3.5 重构 `api/cases.py` 状态流转逻辑：确保状态日志记录四维度，所有状态变更走统一的 `_log_status` 函数

## 4. API Router 重构 — 流程引擎

> 依赖：3.4（案例模块完成后）

- [x] 4.1 重构 `api/flow_config.py`：流程模板 CRUD，步骤管理（增加 `required_materials`/`expected_hours` 字段支持）
- [x] 4.2 重构 `api/flow_engine.py`：启动流程（使用新命名 `CaseWorkflow`），步骤提交与自动推进
- [x] 4.3 新增客户确认退回接口：在 `flow_engine.py` 中增加 `customer-confirm` 端点（支持确认/退回）
- [x] 4.4 步骤退回补充接口：使用新命名重构现有 rollback 逻辑

## 5. API Router 重构 — 升级处理

> 依赖：3.4, 4.2（案例和流程模块完成后）

- [x] 5.1 重构 `api/escalations.py`：发起升级接口，增加重复升级校验
- [x] 5.2 新增恢复流程接口：读取 `interrupted_status`/`interrupted_step`，恢复案例和流程实例状态
- [x] 5.3 新增管理者处理升级接口：填写处理意见、重新指派执行人

## 6. 通知模块

> 依赖：3.5（状态变更逻辑完成后）

- [x] 6.1 新增 `api/notifications.py`：通知列表查询、标记已读、批量已读、未读计数
- [x] 6.2 创建通知服务 `services/notification_service.py`：封装通知生成逻辑，支持4种通知类型（状态变更/任务分配/升级处理/客户确认请求）
- [x] 6.3 在流程启动、需客户确认步骤、升级处理等关键节点集成通知生成调用

## 7. 客户门户 API

> 依赖：3.4, 4.2, 6.1（案例、流程、通知模块完成后）

- [x] 7.1 新增 `api/client_portal.py`：客户门户路由（`/portal/my-cases`、`/portal/my-cases/{id}`、`/portal/my-cases/{id}/workflow`）
- [x] 7.2 客户确认通过/退回接口：复用 `flow_engine.py` 中的 `customer-confirm` 端点
- [x] 7.3 客户资料提交接口：通过 `/api/upload/cases/{id}/material` 上传资料文件
- [x] 7.4 客户数据权限校验：确保客户只能访问与自己关联的案例

## 8. 权限体系增强

> 依赖：3.2（用户模块完成后），可与 3.x 并行

- [x] 8.1 完善 `core/deps.py` 中的 `RoleChecker`：保持现有设计（已满足需求）
- [x] 8.2 为所有 API 端点添加角色权限校验（管理者、业务员、执行人、客户各有对应权限）
- [x] 8.3 实现数据权限过滤：已在 cases/customers 查询中应用 salesperson_id/executor_id/customer_id 过滤

## 9. 文件上传与本地存储

> 依赖：1.9（配置模块完成后），可与 3.x 并行

- [x] 9.1 在 `core/config.py` 中增加 `UPLOAD_DIR` 配置项，默认值为项目根目录下的 `uploads/`
- [x] 9.2 创建文件上传工具 `core/upload.py`：封装文件保存逻辑（按 `materials/material_{id}/`、`licenses/license_{id}/`、`shareholders/shareholder_{id}/` 分目录存储）
- [x] 9.3 在 `main.py` 中挂载 `StaticFiles`，使上传文件可通过 `/uploads/` HTTP 访问
- [x] 9.4 新增 `api/uploads.py`：案例资料上传、营业执照上传、法人/股东身份证上传

## 10. 验证与测试

> 依赖：所有上述任务完成后

- [x] 10.1 启动服务验证所有表创建成功（20张表），初始数据正确（管理员+业务类型+权限）
- [x] 10.2 通过集成测试验证核心流程：创建客户 → 创建案例 → 状态推进 → 启动流程 → 步骤提交 → 客户确认 → 完成
- [x] 10.3 测试升级处理闭环：发起升级 → 管理者处理 → 恢复流程 → 继续执行 → 完成（全程9条状态日志）
- [x] 10.4 测试权限隔离：客户门户仅可见自己的案例
- [x] 10.5 测试客户门户：客户登录(手机号/后六位) → 查看业务列表
- [x] 10.6 导出 API 文档：46 个端点覆盖 10 个模块（认证/用户/客户/案例/流程配置/流程执行/升级/通知/客户门户/文件上传）

