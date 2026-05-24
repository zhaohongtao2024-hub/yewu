## ADDED Requirements

### Requirement: 客户档案 CRUD
系统 SHALL 支持客户（自然人/联系人）的创建、查询、编辑、停用操作。客户表包含姓名、电话、邮箱、微信号、地址、备注、归属业务员等字段。

#### Scenario: 业务员创建新客户
- **WHEN** 业务员填写客户姓名和联系方式并提交
- **THEN** 系统 SHALL 创建客户记录，自动设置 `salesperson_id` 为当前业务员

#### Scenario: 业务员仅能查看自己的客户
- **WHEN** 业务员请求客户列表
- **THEN** 系统 SHALL 仅返回 `salesperson_id` 等于当前用户的客户

#### Scenario: 管理者可查看全部客户
- **WHEN** 管理者请求客户列表
- **THEN** 系统 SHALL 返回所有客户记录

---

### Requirement: 客户关联公司管理
系统 SHALL 支持为一个客户关联多家公司，每家公司包含完整的工商信息（公司名称、统一社会信用代码、注册地址、注册资本、经营范围）和法人信息（法人姓名、身份证号、身份证照片正反面、有效期、联系电话）以及证照信息（营业执照照片、有效期）。

#### Scenario: 为客户添加关联公司
- **WHEN** 业务员在客户详情中添加新公司，填写公司名称
- **THEN** 系统 SHALL 创建 `customer_companies` 记录并关联到该客户

#### Scenario: 编辑公司工商信息
- **WHEN** 业务员更新公司的统一社会信用代码或注册地址
- **THEN** 系统 SHALL 更新对应 `customer_companies` 记录的字段

#### Scenario: 公司法人信息完整录入
- **WHEN** 业务员填写法人姓名、身份证号、上传身份证正反面照片
- **THEN** 系统 SHALL 将法人信息和照片路径存储到 `customer_companies` 记录中

---

### Requirement: 公司股东管理
系统 SHALL 支持为一家公司管理多名股东（自然人股东或企业股东），记录每位股东的身份信息、持股比例和职务标识（法人代表、监事、执行董事）。

#### Scenario: 添加自然人股东
- **WHEN** 用户为公司添加一名自然人股东，填写姓名、身份证号、持股比例
- **THEN** 系统 SHALL 创建 `customer_shareholders` 记录，`shareholder_type` 为 `natural`

#### Scenario: 添加企业股东
- **WHEN** 用户为公司添加一名企业股东，填写企业名称、统一社会信用代码、持股比例
- **THEN** 系统 SHALL 创建 `customer_shareholders` 记录，`shareholder_type` 为 `company`

#### Scenario: 标记股东职务
- **WHEN** 用户将某位股东标记为法人代表
- **THEN** 系统 SHALL 设置 `is_legal_person = 1`，同一公司下至多一位股东可为法人代表

#### Scenario: 持股比例校验
- **WHEN** 用户保存公司的股东列表
- **THEN** 系统 SHOULD 提示所有股东持股比例之和是否等于 100%（提示但不阻止）

---

### Requirement: 客户联系人管理
系统 SHALL 支持为一个客户维护多名联系人，包含联系人姓名、电话、邮箱、职位、是否为主联系人。

#### Scenario: 添加联系人
- **WHEN** 用户为客户添加一名联系人
- **THEN** 系统 SHALL 创建 `customer_contacts` 记录

#### Scenario: 设置主联系人
- **WHEN** 用户将某联系人标记为主联系人
- **THEN** 系统 SHALL 设置 `is_primary = 1`，同一客户下至多一名主联系人

---

### Requirement: 客户账号自动创建
系统 SHALL 在业务员创建客户时，若客户填写了手机号，自动为其创建系统账号。登录账号为客户手机号，初始密码为手机号后六位。客户不支持自主注册。

#### Scenario: 创建客户时自动创建系统账号
- **WHEN** 业务员创建客户并填写了手机号
- **THEN** 系统 SHALL 自动在 `users` 表创建记录（`username` = 手机号，`password_hash` = hash(手机号后六位)），分配 `customer` 角色，并将 `customers.user_id` 指向新用户

#### Scenario: 创建客户时未填写手机号
- **WHEN** 业务员创建客户但未填写手机号
- **THEN** 系统 SHALL 不创建系统账号，`customers.user_id` 保持为 NULL

#### Scenario: 后续补充手机号时创建账号
- **WHEN** 业务员为已有客户补充手机号，且该客户尚无系统账号
- **THEN** 系统 SHALL 自动创建系统账号，规则同上

#### Scenario: 手机号已被其他用户占用
- **WHEN** 创建客户时填写的手机号已存在于 `users` 表中
- **THEN** 系统 SHALL 提示"该手机号已被注册"，不创建客户记录

