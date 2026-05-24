## Why

系统已完成第一轮原型开发，但产品需求文档与实际代码实现之间存在大量偏差：命名不一致、数据模型简化、核心子模块缺失、状态日志维度不足。需要在继续开发前，对需求和数据库设计做一次系统性审视与对齐，确保后续开发有明确、一致的基准。

## What Changes

### 命名与概念统一
- **BREAKING** 统一核心实体命名：决定使用 `案例(case)` 还是 `业务单(order)` 作为核心概念，全局统一表名、API 路径、前端路由
- 统一需求文档与代码中表名、字段名、枚举值的对应关系

### 客户模型重构
- **BREAKING** 重新设计客户（Customer）、公司（Company）、股东（Shareholder）三者的关系模型
- 客户表补全工商信息、法人详细信息、证照影像路径等字段
- 新增股东/法人股东子表（customer_shareholders），支持持股比例、职务标识

### 签约合同模型清理
- **BREAKING** 消除 business_orders 和 order_contracts 之间的金额字段冗余
- 明确一案一合同还是一案多合同

### 状态流转日志增强
- **BREAKING** 状态日志表从单维度(from_status/to_status)扩展为双维度(from_primary/to_primary + from_secondary/to_secondary)
- 补全操作审计的完整性

### 业务类型关系明确
- 明确业务单与业务类型的关系：一对一 vs 多对多（需讨论决策）
- 解决代码中 `business_type`/`business_subtype` 旧字段与 `biz_order_types` 新关联表共存的混乱

### 缺失功能补全规划
- 客户端门户模块规划
- 超时预警机制设计
- 升级处理后"恢复流程"操作
- 通知系统设计
- 统计分析/仪表盘数据接口

## 需求 vs 代码偏差分析

| 偏差类别 | 需求文档 | 代码实现 | 影响程度 |
|---|---|---|---|
| 核心表名 | cases | business_orders | 🔴 高 |
| 资料表名 | case_materials | order_materials | 🔴 高 |
| 合同表名 | contracts | order_contracts | 🟡 中 |
| 流程实例 | case_workflows | flow_instances | 🟡 中 |
| 步骤实例 | case_workflow_steps | flow_instance_steps | 🟡 中 |
| 状态日志 | case_status_logs(四维) | status_logs(二维) | 🔴 高 |
| 客户表字段 | 含企业工商+法人详细 | 简化字段 | 🔴 高 |
| 股东子表 | customer_shareholders | 未实现 | 🔴 高 |
| 业务类型关系 | 一对一(FK) | 多对多(关联表) | 🟡 中 |
| 合同金额 | 仅在contracts表 | 同时在orders+contracts | 🟡 中 |
| 权限表 | 无(角色硬编码) | permissions表(代码新增) | 🟢 低 |
| 知识库 | 仅提到概念 | knowledge_articles表(代码新增) | 🟢 低 |
| 联系人管理 | 未提到 | customer_contacts表(代码新增) | 🟢 低 |

## Capabilities

### New Capabilities
- `customer-management`: 客户档案管理，包含客户基本信息、关联公司、股东信息的完整 CRUD 及数据模型定义
- `case-lifecycle`: 业务案例生命周期管理，包含案例创建、状态流转规则、签约付款、状态日志审计
- `workflow-engine`: 流程引擎，包含模板管理、流程实例化、步骤执行、客户确认、退回补充
- `role-permission`: 角色与权限体系，包含四角色定义、菜单权限、操作权限、数据权限规则
- `escalation-handling`: 升级处理机制，包含升级发起、管理者介入、恢复流程的完整闭环
- `notification-system`: 通知系统，覆盖状态变化通知、超时预警、升级提醒
- `client-portal`: 客户端门户，客户自助查看业务进度、提交资料、确认结果
- `data-model`: 数据库表结构定义，统一命名规范、字段规范、关系定义

### Modified Capabilities
（无现有 specs，全部为新建）

## Impact

### 数据库
- 需要全面的数据库迁移（建议原型阶段直接重建）
- 影响所有 14+ 张表的命名和部分字段定义
- 新增 customer_shareholders 表

### 后端代码
- 所有 ORM Model 需要重命名/重构
- 所有 API Router 的路径和 Schema 需要调整
- 状态日志记录逻辑需要扩展

### 前端代码
- API 调用路径变更
- 数据字段名变更
- 需新增客户门户模块

### 已有数据
- 原型阶段数据量有限，建议重建数据库而非迁移
