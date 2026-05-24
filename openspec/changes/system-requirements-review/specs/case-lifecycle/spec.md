## ADDED Requirements

### Requirement: 案例创建（需求登记）
系统 SHALL 支持业务员创建新案例，必填字段包括：案例标题、客户ID、关联公司、业务类型。案例编号 SHALL 系统自动生成，格式为 `C + YYYYMMDD + 4位序号`（如 C202605230001）。

#### Scenario: 业务员创建新案例
- **WHEN** 业务员选择客户、选择关联公司、选择业务类型、填写标题并提交
- **THEN** 系统 SHALL 创建案例记录，初始状态为 `意向阶段-洽谈中`，`salesperson_id` 设为当前用户

#### Scenario: 创建案例时可同时登记新公司
- **WHEN** 业务员勾选"新公司"并填写公司名称
- **THEN** 系统 SHALL 先创建 `customer_companies` 记录，再将案例关联到新公司

#### Scenario: 一个案例可选择多个业务类型
- **WHEN** 业务员在创建案例时选择了"法人变更"和"股权变更"两个业务类型
- **THEN** 系统 SHALL 在 `case_business_types` 表中创建两条关联记录

---

### Requirement: 状态定义与枚举
系统 SHALL 定义以下状态枚举：

**一级状态**：意向阶段(intention)、办理阶段(processing)、升级处理(escalated)、完成阶段(completed)

**二级状态**：
- 意向阶段：洽谈中(negotiating)、资料待提供(material_pending)、待签约付款(pending_contract)
- 办理阶段：已立项(project_started)、流程执行中(flow_executing)、待客户确认(pending_confirm)
- 升级处理：升级处理(escalation)
- 完成阶段：处理完成(process_done)、实际工作准备就绪(ready_for_handover)

#### Scenario: 二级状态与一级状态的映射校验
- **WHEN** 系统设置案例的二级状态
- **THEN** 系统 SHALL 自动推导并设置对应的一级状态，不允许不匹配的组合

---

### Requirement: 状态流转规则
系统 SHALL 严格遵循以下状态流转规则，不允许跳跃式流转：

| 当前二级状态 | 触发动作 | 目标二级状态 |
|---|---|---|
| 洽谈中 | 发送资料 | 资料待提供 |
| 资料待提供 | 更新跟进结果 | 待签约付款 |
| 待签约付款 | 确认签约付款完成 | 已立项 |
| 已立项 | 分配执行流程 | 流程执行中 |
| 流程执行中 | 提交当前步骤(非最后一步) | 流程执行中(下一步) |
| 流程执行中 | 提交当前步骤(最后一步) | 处理完成 或 待客户确认 |
| 待客户确认 | 客户确认通过 | 下一步骤 或 处理完成 |
| 任一状态 | 升级处理 | 升级处理 |
| 升级处理 | 恢复流程 | 原中断状态 |
| 处理完成 | 确认移交 | 实际工作准备就绪 |

#### Scenario: 正常正向流转
- **WHEN** 案例处于"洽谈中"，业务员执行"发送资料"操作
- **THEN** 案例二级状态 SHALL 变为"资料待提供"，一级状态 SHALL 保持"意向阶段"

#### Scenario: 跨一级状态流转
- **WHEN** 案例处于"待签约付款"，业务员执行"确认签约付款完成"
- **THEN** 案例二级状态 SHALL 变为"已立项"，一级状态 SHALL 从"意向阶段"变为"办理阶段"

#### Scenario: 非法流转被拒绝
- **WHEN** 案例处于"洽谈中"，尝试直接设置为"已立项"
- **THEN** 系统 SHALL 拒绝该操作并返回错误信息

#### Scenario: 升级处理记录中断状态
- **WHEN** 案例从任一状态发起升级处理
- **THEN** 系统 SHALL 记录中断时的二级状态到 `escalations.interrupted_status`，以便恢复

---

### Requirement: 状态变更审计日志
系统 SHALL 在每次状态变更时自动写入 `case_status_logs` 记录，包含变更前后的一级/二级状态、触发动作、操作人和时间戳。

#### Scenario: 任意状态变更均有日志
- **WHEN** 案例的一级或二级状态发生任何变更
- **THEN** 系统 SHALL 自动创建一条 `case_status_logs` 记录，`from_primary/from_secondary` 记录变更前状态，`to_primary/to_secondary` 记录变更后状态

#### Scenario: 查询案例的完整状态历史
- **WHEN** 用户请求查看案例的状态流转记录
- **THEN** 系统 SHALL 返回该案例的所有 `case_status_logs` 记录，按时间正序排列

---

### Requirement: 资料管理
系统 SHALL 支持业务员记录发送给客户的资料（send 类型）和客户提交的资料（receive 类型），包含资料名称、文件路径、说明和操作时间。

#### Scenario: 记录发送资料
- **WHEN** 业务员记录向客户发送了变更资料
- **THEN** 系统 SHALL 创建 `case_materials` 记录，`type` 为 `send`

#### Scenario: 首次发送资料触发状态推进
- **WHEN** 案例处于"洽谈中"，业务员首次记录发送资料
- **THEN** 案例状态 SHALL 自动推进为"资料待提供"

---

### Requirement: 签约付款管理
系统 SHALL 支持一案一合同，通过 `contracts` 表记录合同编号、合同金额、已付金额、付款状态、签约时间等信息。

#### Scenario: 录入签约信息
- **WHEN** 业务员为案例录入合同金额和合同编号
- **THEN** 系统 SHALL 创建 `contracts` 记录

#### Scenario: 确认签约付款完成推进状态
- **WHEN** 案例处于"待签约付款"，业务员确认签约付款完成
- **THEN** 案例状态 SHALL 从"意向阶段-待签约付款"推进为"办理阶段-已立项"

#### Scenario: 付款状态自动判定
- **WHEN** `paid_amount` 等于 `contract_amount`
- **THEN** `payment_status` SHALL 为"已付清"
- **WHEN** `paid_amount` 大于 0 且小于 `contract_amount`
- **THEN** `payment_status` SHALL 为"部分付款"

---

### Requirement: 案例查询与过滤
系统 SHALL 支持按一级状态、关键字（标题/编号）过滤案例列表，并根据角色进行数据权限控制。

#### Scenario: 业务员查看自己的案例
- **WHEN** 业务员请求案例列表
- **THEN** 系统 SHALL 仅返回 `salesperson_id` 等于当前用户的案例

#### Scenario: 执行人查看分配给自己的案例
- **WHEN** 执行人请求案例列表
- **THEN** 系统 SHALL 仅返回 `executor_id` 等于当前用户的案例

#### Scenario: 管理者查看全部案例
- **WHEN** 管理者请求案例列表
- **THEN** 系统 SHALL 返回所有案例
