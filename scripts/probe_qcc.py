"""
第二轮探测：专门分析登录按钮 + 验证码 + 公司详情页结构
确保先手动登录一次，保存 session，后续自动复用

用法：
  source venv/bin/activate
  python scripts/probe_qcc2.py
"""

import asyncio
import json
import os


TARGET_URL = "https://www.qcc.com/firm/82f0b09e72a82c81edcc745b3f345a08.html"
QCC_USERNAME = "18920111688"
QCC_PASSWORD = "Ab23456"
SESSION_FILE = ".qcc_session.json"


async def main():
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=200)
        ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
        )
        page = await ctx.new_page()

        # ── 1. 登录 ──
        print(">> 访问登录页...")
        await page.goto("https://www.qcc.com/user_login", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # 点击「密码登录」tab
        tab = page.locator('.qcc-login-phone-tabs-item:has-text("密码登录")')
        if await tab.count() > 0:
            await tab.click()
            print(">> 点击「密码登录」tab 成功")
            await asyncio.sleep(1)
        else:
            print("!! 未找到密码登录tab，尝试直接查找密码输入框")

        # 打印所有 button
        buttons = await page.locator("button").all()
        print(f"\n== 登录页所有 button ({len(buttons)} 个) ==")
        for i, btn in enumerate(buttons[:20]):
            try:
                text = (await btn.inner_text()).strip()
                cls = await btn.get_attribute("class") or ""
                t = await btn.get_attribute("type") or ""
                visible = await btn.is_visible()
                print(f"  [{i}] type={t}, visible={visible}, text={text!r}, class={cls[:80]}")
            except Exception as e:
                print(f"  [{i}] error: {e}")

        # 填入账号密码
        username_el = page.locator('input[placeholder="请输入手机号码/用户名"]').first
        pwd_el = page.locator('input[type="password"]').first

        if await username_el.is_visible():
            await username_el.click()
            await username_el.fill(QCC_USERNAME)
            print(f"\n>> 已填写账号: {QCC_USERNAME}")

        if await pwd_el.is_visible():
            await pwd_el.click()
            await pwd_el.fill(QCC_PASSWORD)
            print(">> 已填写密码")

        await page.screenshot(path="/tmp/qcc2_filled.png")
        print(">> 填写后截图: /tmp/qcc2_filled.png")

        # 打印当前所有可见 button
        print("\n== 填写后可见 button ==")
        for i, btn in enumerate(buttons[:20]):
            try:
                visible = await btn.is_visible()
                if visible:
                    text = (await btn.inner_text()).strip()
                    cls = await btn.get_attribute("class") or ""
                    print(f"  [{i}] text={text!r}, class={cls[:80]}")
            except Exception:
                pass

        # 尝试找登录按钮
        # 探测确认：真实按钮 text="立即登录" class=qccd-btn-primary qccd-btn-lg
        login_btn_candidates = [
            'button:has-text("立即登录")',
            '.qccd-btn-lg.qccd-btn-primary',
            'button:has-text("登录")',
            '.qccd-btn-primary',
            'button[type="submit"]',
        ]
        print("\n== 查找登录按钮 ==")
        for sel in login_btn_candidates:
            try:
                el = page.locator(sel).first
                cnt = await el.count()
                visible = await el.is_visible() if cnt > 0 else False
                text = (await el.inner_text()).strip() if cnt > 0 else ''
                cls = await el.get_attribute("class") if cnt > 0 else ''
                print(f"  sel={sel!r}: count={cnt}, visible={visible}, text={text!r}, class={cls!r}")
            except Exception as e:
                print(f"  sel={sel!r}: error={e}")

        # 点击登录按钮（尝试第一个可见的）
        print("\n>> 尝试点击登录按钮...")
        clicked = False
        for sel in login_btn_candidates:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=1000):
                    await el.click()
                    print(f"  点击: {sel!r}")
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            print("  !! 未找到可点击的登录按钮，请手动点击登录")

        await asyncio.sleep(2)
        await page.screenshot(path="/tmp/qcc2_after_click.png")
        print(f">> 点击后截图: /tmp/qcc2_after_click.png, URL: {page.url}")

        # 检查是否有验证码
        captcha_selectors = [
            '[class*="captcha"]',
            '[class*="slider"]',
            '[class*="verify"]',
            '[id*="captcha"]',
            'canvas',
            '.nc-container',  # 阿里验证码
        ]
        print("\n== 检查验证码元素 ==")
        for sel in captcha_selectors:
            try:
                el = page.locator(sel)
                cnt = await el.count()
                if cnt > 0:
                    cls = await el.first.get_attribute("class") or ""
                    print(f"  ⚠️  发现: {sel!r}, count={cnt}, class={cls[:80]!r}")
            except Exception:
                pass

        print("\n>> ⚠️  若出现极验滑块验证码，请在浏览器中手动完成！")
        print(">> 等待 60 秒（手动完成验证码后继续）...")

        # 每5秒检测一次是否已成功登录
        for i in range(12):
            await asyncio.sleep(5)
            current = page.url
            if 'login' not in current.lower():
                print(f">> ✅ 第{(i+1)*5}秒检测到登录成功！")
                break
            print(f">> [{(i+1)*5}s] 等待中... URL: {current}")

        logged_in = 'login' not in page.url.lower()
        print(f">> 最终登录状态: {'✅ 已登录' if logged_in else '❌ 未登录'}, URL: {page.url}")

        if logged_in:
            # 保存 session
            state = await ctx.storage_state()
            with open(SESSION_FILE, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            print(f">> Session 已保存到 {SESSION_FILE}")

            # ── 2. 访问公司详情页 ──
            print(f"\n>> 访问详情页: {TARGET_URL}")
            await page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            await page.screenshot(path="/tmp/qcc2_detail.png")
            print(f"  URL: {page.url}")
            print(f"  标题: {await page.title()}")

            # ── 3. 分析详情页结构 ──
            print("\n== 含「统一社会信用代码」的元素 ==")
            els = await page.locator("*:has-text('统一社会信用代码')").all()
            for el in els[:8]:
                try:
                    tag = await el.evaluate("el => el.tagName")
                    cls = await el.get_attribute("class") or ""
                    children = await el.evaluate("el => el.children.length")
                    text = (await el.inner_text())[:120].replace('\n', ' ')
                    if children <= 3:  # 叶子节点优先
                        print(f"  *** <{tag}> class={cls[:60]!r}: {text!r}")
                    else:
                        print(f"      <{tag}>(children={children}) class={cls[:40]!r}: {text[:60]!r}")
                except Exception:
                    pass

            print("\n== 含「注册地址」的元素 ==")
            els = await page.locator("*:has-text('注册地址')").all()
            for el in els[:6]:
                try:
                    tag = await el.evaluate("el => el.tagName")
                    cls = await el.get_attribute("class") or ""
                    children = await el.evaluate("el => el.children.length")
                    text = (await el.inner_text())[:150].replace('\n', ' ')
                    if children <= 3:
                        print(f"  *** <{tag}> class={cls[:60]!r}: {text!r}")
                    else:
                        print(f"      <{tag}>(children={children}): {text[:60]!r}")
                except Exception:
                    pass

            print("\n== 含「法定代表人」的元素 ==")
            els = await page.locator("*:has-text('法定代表人')").all()
            for el in els[:6]:
                try:
                    tag = await el.evaluate("el => el.tagName")
                    cls = await el.get_attribute("class") or ""
                    text = (await el.inner_text())[:150].replace('\n', ' ')
                    children = await el.evaluate("el => el.children.length")
                    if children <= 3:
                        print(f"  *** <{tag}> class={cls[:60]!r}: {text!r}")
                    else:
                        print(f"      <{tag}>(children={children}): {text[:60]!r}")
                except Exception:
                    pass

            print("\n== 含「股东」的元素（最多5层子节点）==")
            els = await page.locator("*:has-text('股东')").all()
            for el in els[:10]:
                try:
                    tag = await el.evaluate("el => el.tagName")
                    cls = await el.get_attribute("class") or ""
                    children = await el.evaluate("el => el.children.length")
                    text = (await el.inner_text())[:120].replace('\n', ' ')
                    if children <= 2 and len(text.strip()) < 100:
                        print(f"  *** <{tag}> class={cls[:60]!r}: {text!r}")
                except Exception:
                    pass

            # 所有 table
            print("\n== 页面所有 table ==")
            tables = await page.locator("table").all()
            for i, tbl in enumerate(tables[:8]):
                try:
                    cls = await tbl.get_attribute("class") or ""
                    rows = await tbl.locator("tr").count()
                    first_row = (await tbl.locator("tr").first.inner_text())[:100].replace('\n', '|')
                    print(f"  table[{i}] class={cls!r}, rows={rows}: {first_row!r}")
                except Exception:
                    pass

            # 保存 HTML
            html = await page.content()
            with open("/tmp/qcc2_detail.html", "w", encoding="utf-8") as f:
                f.write(html)
            print("\n>> 完整 HTML 已保存到 /tmp/qcc2_detail.html")

        else:
            print(">> 未登录，无法访问详情页")

        input("\n按 Enter 关闭浏览器...")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
