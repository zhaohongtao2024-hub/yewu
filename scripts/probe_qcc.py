"""
分析 qcc.com 页面 DOM 结构的探测脚本
运行后输出关键字段的 CSS selector 信息

用法：
  source venv/bin/activate
  python scripts/probe_qcc.py
"""

import asyncio
import json
import sys


TARGET_URL = "https://www.qcc.com/firm/82f0b09e72a82c81edcc745b3f345a08.html"
QCC_USERNAME = "18920111688"
QCC_PASSWORD = "Ab23456"
SESSION_FILE = ".qcc_session.json"


async def main():
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # 有头模式，方便观察
        ctx = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
        )
        page = await ctx.new_page()

        # ── 1. 登录 ──
        print(">> 正在访问登录页...")
        await page.goto("https://www.qcc.com/user_login", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # 截图看当前状态
        await page.screenshot(path="/tmp/qcc_login.png")
        print(">> 登录页截图已保存到 /tmp/qcc_login.png")

        # 打印所有 input 元素
        inputs = await page.locator("input").all()
        print(f"\n== 登录页 input 元素 ({len(inputs)} 个) ==")
        for i, inp in enumerate(inputs):
            try:
                t = await inp.get_attribute("type") or "text"
                ph = await inp.get_attribute("placeholder") or ""
                name = await inp.get_attribute("name") or ""
                cls = await inp.get_attribute("class") or ""
                print(f"  [{i}] type={t}, name={name}, placeholder={ph}, class={cls[:60]}")
            except Exception as e:
                print(f"  [{i}] error: {e}")

        # 打印所有 tab/切换按钮
        tabs = await page.locator("li, .tab, .tab-item, [class*='tab']").all()
        print(f"\n== 可能的 tab 元素 ==")
        for i, tab in enumerate(tabs[:20]):
            try:
                text = (await tab.inner_text()).strip()
                cls = await tab.get_attribute("class") or ""
                if text:
                    print(f"  [{i}] text={text!r}, class={cls[:60]}")
            except Exception:
                pass

        # ── 尝试切换到密码登录并登录 ──
        print("\n>> 尝试切换到账号密码登录...")

        # 找到密码 tab
        for sel in ['text=账号密码登录', 'text=密码登录', '[data-type="pwd"]', 'li:has-text("密码")']:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    await el.click()
                    print(f"  点击了: {sel}")
                    await asyncio.sleep(1)
                    break
            except Exception:
                pass

        await page.screenshot(path="/tmp/qcc_after_tab.png")
        print(">> 切换后截图: /tmp/qcc_after_tab.png")

        # 填写账号
        for sel in ['input[name="username"]', 'input[placeholder*="手机"]', 'input[type="text"]']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.fill(QCC_USERNAME)
                    print(f"  填写账号: {sel}")
                    break
            except Exception:
                pass

        # 填写密码
        for sel in ['input[type="password"]', 'input[placeholder*="密码"]']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.fill(QCC_PASSWORD)
                    print(f"  填写密码: {sel}")
                    break
            except Exception:
                pass

        await page.screenshot(path="/tmp/qcc_filled.png")
        print(">> 填写后截图: /tmp/qcc_filled.png")

        # 点击登录
        for sel in ['button[type="submit"]', 'button:has-text("登录")', '.login-btn']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.click()
                    print(f"  点击登录: {sel}")
                    break
            except Exception:
                pass

        print(">> 等待登录完成... (若出现验证码请手动完成)")
        await asyncio.sleep(5)
        await page.screenshot(path="/tmp/qcc_after_login.png")
        print(f"  当前 URL: {page.url}")
        print(">> 登录后截图: /tmp/qcc_after_login.png")

        # ── 2. 访问公司详情页 ──
        print(f"\n>> 访问公司详情页: {TARGET_URL}")
        await page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        await page.screenshot(path="/tmp/qcc_detail.png")
        print(">> 详情页截图: /tmp/qcc_detail.png")
        print(f"  当前 URL: {page.url}")

        # ── 3. 打印页面关键信息 ──
        print("\n== 页面标题 ==")
        print(await page.title())

        # 找所有包含"统一社会信用代码"的元素
        print("\n== 含「统一社会信用代码」的元素 ==")
        els = await page.locator("*:has-text('统一社会信用代码')").all()
        for el in els[:5]:
            try:
                tag = await el.evaluate("el => el.tagName")
                cls = await el.get_attribute("class") or ""
                text = (await el.inner_text())[:100]
                print(f"  <{tag}> class={cls[:60]!r}: {text!r}")
            except Exception:
                pass

        # 找所有包含"注册地址"的元素
        print("\n== 含「注册地址」的元素 ==")
        els = await page.locator("*:has-text('注册地址')").all()
        for el in els[:5]:
            try:
                tag = await el.evaluate("el => el.tagName")
                cls = await el.get_attribute("class") or ""
                text = (await el.inner_text())[:100]
                print(f"  <{tag}> class={cls[:60]!r}: {text!r}")
            except Exception:
                pass

        # 找所有包含"法定代表人"的元素
        print("\n== 含「法定代表人」的元素 ==")
        els = await page.locator("*:has-text('法定代表人')").all()
        for el in els[:5]:
            try:
                tag = await el.evaluate("el => el.tagName")
                cls = await el.get_attribute("class") or ""
                text = (await el.inner_text())[:150]
                print(f"  <{tag}> class={cls[:60]!r}: {text!r}")
            except Exception:
                pass

        # 找股东相关元素
        print("\n== 含「股东」的元素 ==")
        els = await page.locator("*:has-text('股东')").all()
        for el in els[:8]:
            try:
                tag = await el.evaluate("el => el.tagName")
                cls = await el.get_attribute("class") or ""
                text = (await el.inner_text())[:150]
                if len(text.strip()) < 200:
                    print(f"  <{tag}> class={cls[:60]!r}: {text!r}")
            except Exception:
                pass

        # 找页面所有 table
        print("\n== 页面 table 元素 ==")
        tables = await page.locator("table").all()
        for i, tbl in enumerate(tables[:5]):
            try:
                cls = await tbl.get_attribute("class") or ""
                text = (await tbl.inner_text())[:200]
                print(f"  table[{i}] class={cls!r}: {text!r}")
            except Exception:
                pass

        # 保存页面 HTML 用于深度分析
        html = await page.content()
        with open("/tmp/qcc_detail.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("\n>> 完整页面 HTML 已保存到 /tmp/qcc_detail.html")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
