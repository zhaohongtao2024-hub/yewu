## ADDED Requirements

### Requirement: 通知生成规则
系统 SHALL 在以下事件发生时自动生成通知记录：

| 事件 | 通知对象 | 通知类型 |
|---|---|---|
| 案例状态变更 | 案例关联的业务员和执行人 | status_change |
| 新任务分配（流程启动） | 被分配的执行人 | task_assign |
| 升级处理发起 | 所有管理者 | escalation |
| 客户确认请求 | 案例关联的客户 | confirm_request |
| 超时预警 | 管理者 + 当前责任人 | timeout |

#### Scenario: 案例状态变更通知
- **WHEN** 案例状态从"洽谈中"推进为"资料待提供"
- **THEN** 系统 SHALL 为案例关联的业务员和执行人（如有）各创建一条 `notifications` 记录，`type` 为 `status_change`

#### Scenario: 升级处理通知管理者
- **WHEN** 业务员或执行人发起升级处理
- **THEN** 系统 SHALL 为所有拥有 `manager` 角色的用户创建通知记录，`type` 为 `escalation`

#### Scenario: 新任务分配通知
- **WHEN** 管理者为案例分配执行人并启动流程
- **THEN** 系统 SHALL 为被分配的执行人创建通知记录，`type` 为 `task_assign`

---

### Requirement: 通知查询与标记已读
系统 SHALL 支持用户查询自己的通知列表，并标记为已读。

#### Scenario: 查看未读通知
- **WHEN** 用户请求自己的通知列表
- **THEN** 系统 SHALL 返回 `user_id` 等于当前用户的通知记录，未读通知优先排列

#### Scenario: 标记通知已读
- **WHEN** 用户点击某条通知
- **THEN** 系统 SHALL 将 `notifications.is_read` 设为 1

#### Scenario: 批量标记已读
- **WHEN** 用户点击"全部已读"
- **THEN** 系统 SHALL 将当前用户所有未读通知的 `is_read` 设为 1

---

### Requirement: 未读通知计数
系统 SHALL 提供接口返回当前用户的未读通知数量，用于前端顶部导航栏的红点提示。

#### Scenario: 获取未读计数
- **WHEN** 前端请求当前用户的未读通知数量
- **THEN** 系统 SHALL 返回 `is_read = 0` 且 `user_id` 等于当前用户的通知总数

---

### Requirement: 超时预警（预留设计）
系统 SHALL 预留超时预警的数据结构，本期不实现定时任务调度。

#### Scenario: 流程步骤超时预留
- **WHEN** 管理者在流程模板步骤中配置 `expected_hours`
- **THEN** 系统 SHALL 存储该值，后续版本可据此判断步骤是否超时

#### Scenario: 超时预警通知（本期不实现）
- **WHEN** 某个流程步骤的执行时间超过 `expected_hours`
- **THEN** 系统 SHOULD（后续版本）自动生成 `timeout` 类型的通知
