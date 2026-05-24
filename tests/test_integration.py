"""
集成测试脚本：对重构后的流程协同系统后端进行全流程集成测试。
使用测试专用数据库 (flow_collab_test.db) 和测试上传目录 (uploads_test)，
不影响正在运行的开发环境。
"""

import os
import sys
import shutil
import io

# 确保能找到 app 目录
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 1. 关键：在导入任何 app 模块前，设置测试环境变量
os.environ["DATABASE_URL"] = "sqlite:///./flow_collab_test.db"
os.environ["UPLOAD_DIR"] = "uploads_test"

# 2. 关键：在导入任何 db 模块或 app 模块前，先物理删除测试数据库文件，避免连接句柄失效
db_file = "flow_collab_test.db"
if os.path.exists(db_file):
    try:
        os.remove(db_file)
        print(f"✓ 物理清理旧测试数据库: {db_file}")
    except Exception as e:
        print(f"⚠️ 无法物理删除 {db_file}: {e}")

# 3. 清理测试上传目录
upload_dir = "uploads_test"
if os.path.exists(upload_dir):
    try:
        shutil.rmtree(upload_dir)
        print(f"✓ 清理测试上传目录: {upload_dir}")
    except Exception as e:
        print(f"⚠️ 无法清理测试上传目录: {e}")

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, engine, Base


def print_title(title: str):
    print("=" * 60)
    print(f" {title} ".center(60, "="))
    print("=" * 60)


def print_step(step_name: str):
    print(f"\n▶ 正在验证: {step_name}...")


def print_success(msg: str):
    print(f"  ✓ {msg}")


def clean_db():
    print_step("初始化测试数据库表结构")
        
    # 创表
    from app.core.database import engine, Base
    # 显式导入所有 models 以便创表
    from app.models import user, customer, case, flow, escalation, status_log, notification, knowledge  # noqa
    Base.metadata.create_all(bind=engine)
    print_success("测试数据库表结构构建成功")

    # 运行初始化数据
    from scripts.init_data import main as init_db_main
    init_db_main()
    print_success("初始数据加载成功 (系统管理员、9个业务类型、29个权限规则)")


def test_main():
    # 1. 数据库清理与初始化
    clean_db()

    client = TestClient(app)

    # 2. 管理员登录
    print_step("管理员登录")
    resp = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200, f"登录失败: {resp.text}"
    token = resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {token}"}
    print_success("管理员登录成功，获取 token")

    # 3. 创建业务员和执行人账号
    print_step("创建业务员和执行人")
    # 业务员
    resp = client.post("/api/users", json={
        "username": "sales_zhang",
        "password": "password123",
        "display_name": "业务员张三",
        "roles": ["salesperson"],
        "phone": "13911112222",
        "email": "zhang@example.com"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    sales_id = resp.json()["id"]
    print_success(f"业务员创建成功: zhang (ID={sales_id})")

    # 执行人
    resp = client.post("/api/users", json={
        "username": "exec_li",
        "password": "password123",
        "display_name": "执行人李四",
        "roles": ["executor"],
        "phone": "13933334444",
        "email": "li@example.com"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    exec_id = resp.json()["id"]
    print_success(f"执行人创建成功: li (ID={exec_id})")

    # 验证业务员和执行人下拉接口
    resp = client.get("/api/users/salespersons", headers=admin_headers)
    assert any(u["id"] == sales_id for u in resp.json())
    resp = client.get("/api/users/executors", headers=admin_headers)
    assert any(u["id"] == exec_id for u in resp.json())
    print_success("下拉列表过滤正常（业务员和执行人）")

    # 4. 创建客户（验证自动建账）
    print_step("创建客户（自动建账及密码后六位）")
    customer_phone = "13877778888"
    resp = client.post("/api/customers", json={
        "name": "北京奇科技术有限公司客户代表",
        "phone": customer_phone,
        "email": "client@qike.com",
        "wechat": "wx_client888",
        "address": "北京市朝阳区大屯路",
        "note": "A级意向客户"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    customer = resp.json()
    customer_id = customer["id"]
    print_success(f"客户创建成功: {customer['name']} (ID={customer_id})")

    # 用自动生成的手机号账户登录验证 (初始密码为手机号后六位: 778888)
    resp = client.post("/api/auth/login", data={"username": customer_phone, "password": customer_phone[-6:]})
    assert resp.status_code == 200, "客户自动建账登录失败"
    customer_token = resp.json()["access_token"]
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    print_success(f"客户使用手机号登录成功，自动密码={customer_phone[-6:]}")

    # 5. 客户公司/股东/联系人管理
    print_step("客户关联公司、股东、联系人 CRUD 验证")
    # 创建公司
    resp = client.post(f"/api/customers/{customer_id}/companies", json={
        "company_name": "北京奇科技术有限公司",
        "unified_credit_code": "91110105MA01XXXXXX",
        "legal_person_name": "奇科代表",
        "registered_capital": "1000万",
        "registered_address": "朝阳区大屯路1号",
        "business_scope": "技术开发、技术咨询"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    company = resp.json()
    company_id = company["id"]
    print_success(f"创建客户公司成功: {company['company_name']} (ID={company_id})")

    # 创建股东
    resp = client.post(f"/api/customers/companies/{company_id}/shareholders", json={
        "name": "王五",
        "shareholding_ratio": 60.0,
        "id_type": "身份证",
        "id_no": "11010519900101XXXX"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    shareholder = resp.json()
    shareholder_id = shareholder["id"]
    print_success(f"添加公司股东成功: {shareholder['name']} 占比 {shareholder['shareholding_ratio']}%")

    # 创建联系人
    resp = client.post(f"/api/customers/{customer_id}/contacts", json={
        "name": "赵六",
        "phone": "13566667777",
        "position": "财务经理",
        "email": "zhao@qike.com"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    contact = resp.json()
    print_success(f"添加公司联系人成功: {contact['name']} ({contact['position']})")

    # 6. 案例创建及状态推进
    print_step("案例创建及意向阶段状态流转")
    # 创建业务案例
    resp = client.post("/api/cases", json={
        "title": "北京奇科公司-法人变更及股权变更",
        "description": "需要将法人变更为王五，且将部分股权从其他股东变更为王五",
        "customer_id": customer_id,
        "company_id": company_id,
        "is_new_company": False,
        "business_type_ids": [2, 3]  # 法人变更(2), 股权变更(3)
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    case = resp.json()
    case_id = case["id"]
    print_success(f"新建案例成功: '{case['title']}' (case_no: {case['case_no']})")
    assert case["primary_status"] == "intention"
    assert case["secondary_status"] == "negotiating"
    print_success("初始状态校验正确: 意向(intention) - 洽谈中(negotiating)")

    # 7. 资料管理与签约付款
    print_step("资料管理、录入合同及状态流转")
    # 发送资料 (进行中 → 待收资料)
    resp = client.post(f"/api/cases/{case_id}/status", json={"action": "发送资料"}, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["secondary_status"] == "material_pending"
    print_success("发送资料成功，状态变为: material_pending (待收资料)")

    # 记录资料
    resp = client.post(f"/api/cases/{case_id}/materials", json={
        "material_name": "法人变更委托书",
        "material_type": "receive",
        "description": "已收到签字盖章件",
        "note": "纸质件已存盘"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    print_success("记录收到资料成功")

    # 更新跟进结果 (待收资料 → 待签合同)
    resp = client.post(f"/api/cases/{case_id}/status", json={"action": "更新跟进结果"}, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["secondary_status"] == "pending_contract"
    print_success("更新跟进结果成功，状态变为: pending_contract (待签合同)")

    # 录入合同
    resp = client.post(f"/api/cases/{case_id}/contract", json={
        "contract_no": "HT-QIKE-2026-001",
        "contract_amount": 8000.0,
        "paid_amount": 4000.0,
        "payment_method": "银行转账",
        "note": "尾款在办理完成后结清"
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    print_success(f"录入合同签约完成: {resp.json()['contract_no']} 金额={resp.json()['contract_amount']} 已付={resp.json()['paid_amount']}")

    # 确认签约付款 (待签合同 → 已立项)
    resp = client.post(f"/api/cases/{case_id}/status", json={"action": "确认签约付款完成"}, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["secondary_status"] == "project_started"
    print_success("确认签约付款完成，案例进入已立项状态 (project_started)")

    # 8. 流程配置（创建流程模板）
    print_step("流程配置与模板创建")
    resp = client.post("/api/workflow-templates", json={
        "business_type_id": 2,  # 法人变更
        "name": "北京法人变更标准执行模板",
        "steps": [
            {"step_no": 1, "step_name": "准备工商变更网报资料", "need_customer_confirm": False},
            {"step_no": 2, "step_name": "法人电子签名确认", "need_customer_confirm": True},
            {"step_no": 3, "step_name": "提交工商局窗口审核", "need_customer_confirm": False}
        ]
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    template = resp.json()
    template_id = template["id"]
    print_success(f"创建流程模板成功: {template['name']} (ID={template_id}, 包含 3 个步骤)")

    # 9. 启动案例流程及步骤流转
    print_step("启动流程及步骤流转推进")
    # 启动流程，分配给执行人李四
    resp = client.post(f"/api/cases/{case_id}/workflow", json={
        "template_id": template_id,
        "executor_id": exec_id
    }, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    wf = resp.json()
    assert wf["status"] == "running"
    assert wf["current_step"] == 1
    print_success("启动流程成功，分配执行人，当前执行步骤 1")

    # 用执行人李四登录
    resp = client.post("/api/auth/login", data={"username": "exec_li", "password": "password123"})
    exec_headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    # 提交步骤 1
    resp = client.post(f"/api/cases/{case_id}/workflow/submit-step", json={
        "result": "第一步网报资料已成功填写并提交，无报错"
    }, headers=exec_headers)
    assert resp.status_code == 200, resp.text
    wf = resp.json()
    assert wf["current_step"] == 2
    assert wf["status"] == "running"
    print_success("步骤 1 提交成功，自动进入步骤 2")

    # 提交步骤 2 (步骤 2 配置了需要客户确认)
    resp = client.post(f"/api/cases/{case_id}/workflow/submit-step", json={
        "result": "电子网签短信已下发至原法人与新法人手机，请配合确认"
    }, headers=exec_headers)
    assert resp.status_code == 200, resp.text
    wf = resp.json()
    # 因为需要确认，所以步骤状态应为 pending_confirm 挂起，且 current_step 仍为 2
    assert wf["status"] == "pending_confirm"
    assert wf["current_step"] == 2
    print_success("步骤 2 提交成功，检测到需要客户确认，流程状态变更为: pending_confirm (待客户确认)")

    # 客户登录并退回补充
    print_success("模拟客户查看详情并执行退回处理...")
    resp = client.post(f"/api/cases/{case_id}/workflow/customer-confirm", json={
        "confirmed": False,
        "feedback": "新法人没有收到签名短信，请重新发送"
    }, headers=customer_headers)
    assert resp.status_code == 200, resp.text
    wf = resp.json()
    assert wf["status"] == "running"
    print_success("客户退回成功，流程回到进行中 (running) 状态")

    # 执行人重新提交步骤 2
    resp = client.post(f"/api/cases/{case_id}/workflow/submit-step", json={
        "result": "已重新触发网签通道并下发，请查收"
    }, headers=exec_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "pending_confirm"
    print_success("执行人重发后重新提交步骤 2")

    # 客户登录并确认通过
    resp = client.post(f"/api/cases/{case_id}/workflow/customer-confirm", json={
        "confirmed": True,
        "feedback": "已完成电子签名"
    }, headers=customer_headers)
    assert resp.status_code == 200, resp.text
    wf = resp.json()
    assert wf["current_step"] == 3
    assert wf["status"] == "running"
    print_success("客户确认通过，自动流转到步骤 3")

    # 10. 升级与恢复机制测试
    print_step("异常与升级处理机制验证")
    # 业务员发起升级
    resp = client.post("/api/auth/login", data={"username": "sales_zhang", "password": "password123"})
    sales_headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    resp = client.post("/api/escalations", json={
        "case_id": case_id,
        "trigger_reason": "工商局反馈公司名称包含禁用词，步骤 3 驳回，需管理者协调"
    }, headers=sales_headers)
    assert resp.status_code == 201, resp.text
    esc = resp.json()
    esc_id = esc["id"]
    print_success(f"发起升级成功 (ID={esc_id})，中段步骤={esc['interrupted_step']}，中断状态={esc['interrupted_status']}")

    # 检查案例主状态是否进入升级中
    resp = client.get(f"/api/cases/{case_id}", headers=admin_headers)
    case_detail = resp.json()
    assert case_detail["primary_status"] == "escalated"
    assert case_detail["secondary_status"] == "escalation"
    assert case_detail["is_escalated"] is True
    print_success("升级中案例状态验证：主状态为 escalated，二级状态为 escalation")

    # 管理员处理升级（重新指派执行人为 admin，并恢复流程运行）
    resp = client.post(f"/api/escalations/{esc_id}/resolve", json={
        "handler_opinion": "协调完毕，修改名称并重新申报，指派管理员直接推进",
        "resolution": "移交管理员处理",
        "new_executor_id": 1,  # 系统管理员 ID = 1
        "restore_flow": True
    }, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "restored"
    print_success("管理员处理升级并恢复流程成功 (状态=restored)")

    # 验证案例状态已恢复为流程执行中
    resp = client.get(f"/api/cases/{case_id}", headers=admin_headers)
    case_detail = resp.json()
    assert case_detail["primary_status"] == "processing"
    assert case_detail["secondary_status"] == "flow_executing"
    assert case_detail["executor_id"] == 1
    assert case_detail["is_escalated"] is False
    print_success("案例已脱离升级挂起，恢复为 flow_executing，执行人成功变更为系统管理员")

    # 管理员登录并提交最后一步，完成流程
    resp = client.post(f"/api/cases/{case_id}/workflow/submit-step", json={
        "result": "变更申报成功，已取得新执照"
    }, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    wf = resp.json()
    assert wf["status"] == "completed"
    
    # 验证案例状态为已完成
    resp = client.get(f"/api/cases/{case_id}", headers=admin_headers)
    case_detail = resp.json()
    assert case_detail["primary_status"] == "completed"
    assert case_detail["secondary_status"] == "process_done"
    print_success("流程最后一步提交，流程实例标记为 completed，案例状态归档为 process_done")

    # 11. 文件上传功能验证
    print_step("文件上传功能验证")
    # 上传案例资料
    file_content = b"Mock License content"
    resp = client.post(
        f"/api/upload/cases/{case_id}/material",
        files={"file": ("licence.pdf", io.BytesIO(file_content), "application/pdf")},
        data={"material_name": "最新版营业执照扫描件", "material_type": "receive"},
        headers=admin_headers
    )
    assert resp.status_code == 200, resp.text
    mat = resp.json()
    print_success(f"案例资料上传成功: {mat['material_name']} -> 存储路径 {mat['file_path']}")
    assert "materials/material_" in mat["file_path"]

    # 验证静态文件访问
    resp = client.get(f"/uploads/{mat['file_path']}")
    assert resp.status_code == 200
    assert resp.content == file_content
    print_success("静态文件服务器挂载验证通过：可通过 HTTP 路径成功读取所传文件")

    # 上传公司营业执照图片
    resp = client.post(
        f"/api/upload/companies/{company_id}/license",
        files={"file": ("license.jpg", io.BytesIO(b"Fake business license image"), "image/jpeg")},
        headers=admin_headers
    )
    assert resp.status_code == 200, resp.text
    print_success(f"公司营业执照图片上传成功: {resp.json()['file_path']}")

    # 上传法人身份证
    resp = client.post(
        f"/api/upload/companies/{company_id}/legal-person-id?side=front",
        files={"file": ("id_front.jpg", io.BytesIO(b"Fake ID card front image"), "image/jpeg")},
        headers=admin_headers
    )
    assert resp.status_code == 200, resp.text
    print_success(f"法人身份证正面图片上传成功: {resp.json()['file_path']}")

    # 12. 通知 system 验证
    print_step("通知系统及未读已读功能验证")
    # 执行人李四登录，查看他收到的任务指派通知
    resp = client.post("/api/auth/login", data={"username": "exec_li", "password": "password123"})
    li_headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
    
    resp = client.get("/api/notifications", headers=li_headers)
    assert resp.status_code == 200, f"拉取李四通知失败: {resp.text}"
    notifications = resp.json()
    print_success(f"执行人李四通知列表拉取成功，通知条数={len(notifications)}")
    assert any("任务分配" in n["title"] for n in notifications), f"李四通知列表中不含任务分配，实际通知: {notifications}"

    # 客户收到确认请求的通知
    resp = client.get("/api/notifications", headers=customer_headers)
    assert resp.status_code == 200, f"拉取客户通知失败: {resp.text}"
    notifications_cust = resp.json()
    assert any("请确认" in n["title"] for n in notifications_cust), f"客户通知列表中不含确认请求，实际通知: {notifications_cust}"
    print_success("客户收到了确认第一步/第二步的系统消息通知")

    # 标记已读
    unread_resp = client.get("/api/notifications/unread-count", headers=customer_headers)
    assert unread_resp.status_code == 200, unread_resp.text
    unread_before = unread_resp.json()["count"]
    print_success(f"客户标记前未读条数: {unread_before}")

    resp_read = client.put("/api/notifications/read-all", headers=customer_headers)
    assert resp_read.status_code == 200, f"全部标记已读失败: {resp_read.text}"
    unread_resp = client.get("/api/notifications/unread-count", headers=customer_headers)
    unread_after = unread_resp.json()["count"]
    assert unread_after == 0, f"标记已读后，未读条数仍为 {unread_after}"
    print_success("客户执行‘全部标记已读’，未读条数变为 0")

    # 13. 客户门户只读与越权防护验证
    print_step("客户门户及越权访问防护验证")
    # 客户访问门户中自己的案例
    resp = client.get("/api/portal/my-cases", headers=customer_headers)
    my_cases = resp.json()
    assert len(my_cases) > 0
    assert my_cases[0]["id"] == case_id
    print_success("客户门户正确读取自己的案例")

    # 尝试访问别人的客户信息（如果是客户身份访问 /customers 接口）
    resp = client.get("/api/customers", headers=customer_headers)
    # 让我们对 get_customer 接口模拟客户越权：
    resp = client.get(f"/api/customers/{customer_id}", headers=customer_headers)
    assert resp.status_code == 403, "安全漏洞！客户不应该有权直接访问管理端 customer 接口"
    print_success("客户访问客户管理接口越权拦截防护生效 (返回 403)")

    # 14. 四维度状态流转日志验证
    print_step("四维度状态流转日志验证")
    resp = client.get(f"/api/cases/{case_id}/status-logs", headers=admin_headers)
    assert resp.status_code == 200, resp.text
    logs = resp.json()
    print_success(f"状态日志条数: {len(logs)}")
    
    # 打印全部状态流转历程
    print("  状态日志历程如下:")
    for log in logs:
        print(f"   - 操作: {log['action']:<12} 原始: ({log['from_primary']},{log['from_secondary']}) -> 目标: ({log['to_primary']},{log['to_secondary']})")

    # 确认日志中是否记录了升级和恢复
    assert any(log["action"] == "发起升级处理" for log in logs)
    assert any(log["action"] == "升级处理完成，恢复流程" for log in logs)
    print_success("四维度状态日志完整记录了升级发起与恢复的原始/目标状态")

    print_title("集成测试全部顺利通过！")


if __name__ == "__main__":
    try:
        test_main()
    except AssertionError as e:
        print(f"\n❌ 测试断言失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试运行中报错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
