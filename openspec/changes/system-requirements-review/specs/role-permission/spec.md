## ADDED Requirements

### Requirement: 四角色定义
系统 SHALL 定义以下四种角色，通过 `user_roles` 表实现用户-角色关联：
- **业务员(salesperson)**：客户接触、需求登记、资料发送、签约付款推进、发起升级处理
- **客户(customer)**：查看业务进度、提交资料、确认结果、补充反馈
- **管理者(manager)**：全局监督、升级介入、资源协调、流程配置
- **流程执行人(executor)**：接收任务、执行流程节点、提交结果

#### Scenario: 一人多角色
- **WHEN** 一个内部员工同时承担业务员和执行人职责
- **THEN** 系统 SHALL 允许在 `user_roles` 表中为该用户同时分配 `salesperson` 和 `executor` 角色

#### Scenario: 客户角色互斥
- **WHEN** 一个用户被设置为客户角色
- **THEN** 系统 SHALL 不允许该用户同时拥有 `salesperson`、`manager`、`executor` 角色

#### Scenario: 非客户角色可兼任
- **WHEN** 一个内部员工需要同时担任业务员、执行人和管理者
- **THEN** 系统 SHALL 允许该用户同时拥有这三个角色

---

### Requirement: 菜单权限控制
系统 SHALL 根据用户角色控制可访问的菜单和页面。

| 角色 | 可访问菜单 |
|---|---|
| 业务员 | 工作台、客户管理、意向阶段跟进 |
| 客户 | 客户门户（我的业务、资料箱） |
| 管理者 | 工作台、客户管理、意向阶段跟进、办理阶段执行、升级处理中心、系统配置 |
| 流程执行人 | 工作台、办理阶段执行 |

#### Scenario: 业务员访问系统配置
- **WHEN** 业务员尝试访问"系统配置"菜单
- **THEN** 系统 SHALL 返回 403 无权限

#### Scenario: 管理者访问全部菜单
- **WHEN** 管理者登录系统
- **THEN** 系统 SHALL 展示所有内部管理菜单

---

### Requirement: 操作权限控制
系统 SHALL 根据用户角色控制可执行的操作。

#### Scenario: 业务员创建客户
- **WHEN** 业务员执行创建客户操作
- **THEN** 系统 SHALL 允许，并自动设置 `salesperson_id` 为当前用户

#### Scenario: 执行人无法创建客户
- **WHEN** 仅拥有执行人角色的用户尝试创建客户
- **THEN** 系统 SHALL 返回 403 无权限

#### Scenario: 管理者修改案例执行人
- **WHEN** 管理者修改案例的 `executor_id`
- **THEN** 系统 SHALL 允许该操作

---

### Requirement: 数据权限控制
系统 SHALL 根据用户角色控制可查看的数据范围。

#### Scenario: 业务员数据范围
- **WHEN** 业务员查询案例列表
- **THEN** 系统 SHALL 仅返回 `salesperson_id` 等于当前用户的案例

#### Scenario: 执行人数据范围
- **WHEN** 执行人查询案例列表
- **THEN** 系统 SHALL 仅返回 `executor_id` 等于当前用户的案例

#### Scenario: 管理者数据范围
- **WHEN** 管理者查询任何数据
- **THEN** 系统 SHALL 返回全部数据（scope = all）

#### Scenario: 客户数据范围
- **WHEN** 客户通过客户门户查询业务
- **THEN** 系统 SHALL 仅返回与该客户关联的案例

---

### Requirement: 用户管理
管理者 SHALL 可以创建系统账号、分配角色、启用/停用用户。

#### Scenario: 创建内部用户
- **WHEN** 管理者创建新用户并分配业务员角色
- **THEN** 系统 SHALL 创建 `users` 记录和 `user_roles` 记录

#### Scenario: 停用用户
- **WHEN** 管理者将某用户设为停用
- **THEN** 系统 SHALL 设置 `is_active = 0`，该用户后续登录 SHALL 被拒绝
