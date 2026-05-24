## ADDED Requirements

### Requirement: 发起升级处理
当业务员或执行人遇到无法继续推进的卡点时，SHALL 可以发起升级处理请求。

#### Scenario: 业务员发起升级处理
- **WHEN** 业务员在案例详情中点击"升级处理"，填写升级原因
- **THEN** 系统 SHALL 创建 `escalations` 记录，记录 `triggered_by`、`trigger_reason`、`interrupted_status`（中断时的二级状态），案例状态变为"升级处理-升级处理"，`cases.is_escalated` 设为 1

#### Scenario: 执行人在流程执行中发起升级处理
- **WHEN** 执行人在流程步骤执行中发起升级处理
- **THEN** 系统 SHALL 额外记录 `interrupted_step`（中断时的步骤序号），流程实例状态变为 `escalated`

#### Scenario: 同一案例不可重复升级
- **WHEN** 案例已处于升级处理状态，再次尝试发起升级
- **THEN** 系统 SHALL 拒绝操作，返回"该案例已在升级处理中"

---

### Requirement: 管理者处理升级
管理者 SHALL 可以查看所有升级案件，填写处理意见，并执行恢复流程或重新指派执行人。

#### Scenario: 管理者填写处理意见
- **WHEN** 管理者查看升级案件并填写处理意见
- **THEN** 系统 SHALL 更新 `escalations.handler_id` 和 `escalations.handler_opinion`

#### Scenario: 重新指派执行人
- **WHEN** 管理者在升级处理中指定新的执行人
- **THEN** 系统 SHALL 更新 `escalations.new_executor_id`，同时更新 `cases.executor_id` 和流程实例的 `executor_id`

#### Scenario: 判定前置流程完成
- **WHEN** 管理者判定升级案件的前置条件已满足
- **THEN** 系统 SHALL 记录 `escalations.resolution`

---

### Requirement: 恢复流程
管理者解决升级卡点后，SHALL 可以执行"恢复流程"操作，将案例恢复到升级前的状态。

#### Scenario: 恢复到中断前状态
- **WHEN** 管理者点击"恢复流程"
- **THEN** 系统 SHALL 读取 `escalations.interrupted_status`，将案例的二级状态恢复为中断前的值，一级状态根据映射自动推导，`cases.is_escalated` 设为 0

#### Scenario: 恢复时有中断步骤
- **WHEN** 升级时记录了 `interrupted_step`
- **THEN** 系统 SHALL 同时恢复流程实例的 `current_step` 为 `interrupted_step`，流程实例状态恢复为 `running`

#### Scenario: 恢复流程自动关闭升级记录
- **WHEN** 管理者执行恢复流程
- **THEN** `escalations.status` SHALL 变为"已恢复"，`escalations.resolved_at` 设为当前时间

---

### Requirement: 升级案件查询
系统 SHALL 支持查看当前处于升级状态的案件列表和历史升级记录。

#### Scenario: 查看当前升级案件
- **WHEN** 管理者查看升级处理中心
- **THEN** 系统 SHALL 返回所有 `escalations.status = '处理中'` 的升级记录及关联案例信息

#### Scenario: 查看案例的升级历史
- **WHEN** 用户查看某个案例的升级历史
- **THEN** 系统 SHALL 返回该案例的所有 `escalations` 记录，按时间倒序排列
