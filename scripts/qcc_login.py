"""
企查查登录 - 交互式版本
========================
直接在终端运行，脚本会在你准备好时才打开浏览器。

运行方式：
  cd /Volumes/D/yewu
  source venv/bin/activate
  python scripts/qcc_login.py
"""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

# ── 读取账号配置 ──────────────────────────────────────
QCC_USERNAME = "18920111688"
QCC_PASSWORD = "Ab23456"
SESSION_FILE = ".qcc_session.json"

env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k == "QCC_USERNAME":
                QCC_USERNAME = v
            elif k == "QCC_PASSWORD":
                QCC_PASSWORD = v
            elif k == "QCC_SESSION_FILE":
                SESSION_FILE = v


def notify(title: str, message: str):
    """macOS 系统通知"""
    try:
        subprocess.run([
            "osascript", "-e",
            f'display notification "{message}" with title "{title}" sound name "Glass"'
        ], check=False, capture_output=True)
    except Exception:
        pass


def beep():
    """终端响铃"""
    print("\a", end="", flush=True)


async def main():
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("❌ 未安装 playwright")
        print("   请运行：pip install playwright && playwright install chromium")
        sys.exit(1)

    # ── 打印横幅 ──
    print()
    print("╔═══════════════════════════════════════════════════╗")
    print("║         企查查登录工具 - 交互式版本               ║")
    print("╠═══════════════════════════════════════════════════╣")
    print(f"║  账号: {QCC_USERNAME:<43}║")
    print(f"║  Session: {SESSION_FILE:<41}║")
    print("╠═══════════════════════════════════════════════════╣")
    print("║  流程：                                           ║")
    print("║  1. 按 Enter 打开企查查登录页面                   ║")
    print("║  2. 浏览器自动填写账号密码                        ║")
    print("║  3. ⚠️  出现滑块 → 手动拖动完成                  ║")
    print("║  4. 登录成功后自动保存并退出                      ║")
    print("╚═══════════════════════════════════════════════════╝")
    print()

    input("  👉 准备好了吗？按 Enter 键打开浏览器...")
    print()

    # macOS 通知提醒
    notify("企查查登录", "浏览器已打开，请完成极验滑块验证码")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            slow_mo=80,
            args=[
                '--lang=zh-CN',
                '--window-size=1280,850',
                '--window-position=100,50',  # 确保窗口可见
            ],
        )
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 850},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        page = await ctx.new_page()

        # 尝试把浏览器窗口置顶（macOS）
        try:
            subprocess.run([
                "osascript", "-e",
                'tell application "Chromium" to activate'
            ], check=False, capture_output=True)
        except Exception:
            pass

        # ── 打开登录页 ──
        print(">> 打开企查查登录页...")
        await page.goto("https://www.qcc.com/user_login", wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(3)

        # ── 切换密码登录 tab ──
        for sel in ['.qcc-login-phone-tabs-item:has-text("密码登录")', 'text=密码登录']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.click()
                    await asyncio.sleep(1.5)
                    print(">> ✅ 已切换到密码登录")
                    break
            except Exception:
                pass

        # ── 填写账号（轮询等待出现）──
        print(">> 填写账号密码...")
        filled_user = False
        for _ in range(20):
            try:
                el = page.locator('input[placeholder="请输入手机号码/用户名"]').first
                if await el.is_visible(timeout=500):
                    await el.click()
                    await el.fill(QCC_USERNAME)
                    filled_user = True
                    break
            except Exception:
                pass
            await asyncio.sleep(0.5)
        print(f"   账号：{'✅ 已填写' if filled_user else '⚠️ 请手动填写 ' + QCC_USERNAME}")

        filled_pwd = False
        for _ in range(20):
            try:
                el = page.locator('input[type="password"]').first
                if await el.is_visible(timeout=500):
                    await el.click()
                    await el.fill(QCC_PASSWORD)
                    filled_pwd = True
                    break
            except Exception:
                pass
            await asyncio.sleep(0.5)
        print(f"   密码：{'✅ 已填写' if filled_pwd else '⚠️ 请手动填写密码'}")

        await asyncio.sleep(0.5)

        # ── 点击立即登录 ──
        login_clicked = False
        for sel in ['button:has-text("立即登录")', 'button.qccd-btn-primary:visible']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.click()
                    login_clicked = True
                    break
            except Exception:
                pass
        print(f"   登录按钮：{'✅ 已点击' if login_clicked else '⚠️ 请手动点击「立即登录」'}")

        # ── 提示完成验证码 ──
        beep()
        print()
        print("  ┌─────────────────────────────────────────────────┐")
        print("  │  🔒 现在请切换到浏览器窗口！                    │")
        print("  │  拖动极验滑块完成验证码 → 登录后自动保存        │")
        print("  └─────────────────────────────────────────────────┘")
        print()
        notify("请操作浏览器", "拖动滑块完成极验验证码，然后登录")

        # ── 轮询等待登录成功 ──
        attempts = 0
        last_print = 0
        while True:
            attempts += 1
            await asyncio.sleep(2)
            current_url = page.url

            is_qcc = "qcc.com" in current_url
            is_loggedin = is_qcc and not any(
                kw in current_url.lower()
                for kw in ["login", "weblogin", "user_login"]
            )

            if is_loggedin:
                beep()
                notify("企查查登录成功", "Session 正在保存...")
                print(f"\n  ✅ 登录成功！当前页面: {current_url}")
                break

            elapsed = attempts * 2
            if elapsed - last_print >= 15:
                last_print = elapsed
                print(f"  [{elapsed}s] 等待中... (当前: {current_url[:60]})")

            if attempts > 600:  # 最多等20分钟
                print("\n  ❌ 超时，请重新运行脚本")
                await browser.close()
                sys.exit(1)

        # ── 保存 Session ──
        await asyncio.sleep(2)
        state = await ctx.storage_state()
        qcc_cookies = [c for c in state.get("cookies", []) if "qcc.com" in c.get("domain", "")]

        session_path = Path(__file__).parent.parent / SESSION_FILE
        session_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

        print()
        print("╔═══════════════════════════════════════════════════╗")
        print("║  ✅ Session 保存成功！                            ║")
        print(f"║  路径: {str(session_path)[:47]:<47}║")
        print(f"║  QCC Cookies: {len(qcc_cookies)} 个{'✅' if qcc_cookies else '⚠️ 可能无效':<36}║")
        print("║  有效期约 7-30 天，过期后重新运行此脚本           ║")
        print("╚═══════════════════════════════════════════════════╝")

        # ── 验证访问公司详情页 ──
        print()
        print(">> 验证 session（访问示例公司详情页）...")
        test_url = "https://www.qcc.com/firm/82f0b09e72a82c81edcc745b3f345a08.html"
        await page.goto(test_url, wait_until="networkidle", timeout=25000)
        await asyncio.sleep(2)

        final_url = page.url
        if "qcc.com" in final_url and "login" not in final_url.lower():
            title = await page.title()
            print(f"  ✅ 详情页访问正常：{title}")
            print()
            print("  🎉 企查查功能已就绪！")
            print("     客户管理→新建客户→输入公司名→点击🔍即可使用")
        else:
            print(f"  ⚠️  详情页重定向至: {final_url}")
            print("  可能需要会员权限，但搜索功能应可使用")

        await asyncio.sleep(3)
        await browser.close()
        print()
        print(">> 完成！浏览器已关闭。")


if __name__ == "__main__":
    asyncio.run(main())
