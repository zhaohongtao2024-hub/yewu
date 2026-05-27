"""
企查查 (qcc.com) 爬虫服务
使用 Playwright 无头浏览器模拟登录、搜索、抓取公司详情。

目标域名：https://www.qcc.com
公司详情页格式：https://www.qcc.com/firm/<hash>.html

Session 缓存策略：
  - 首次登录后将 browser storage state 保存到 QCC_SESSION_FILE
  - 后续请求先尝试加载缓存 session，失效时自动重新登录
"""

import asyncio
import json
import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)

QCC_BASE = "https://www.qcc.com"
QCC_LOGIN_URL = f"{QCC_BASE}/user_login"
QCC_SEARCH_URL = f"{QCC_BASE}/search#keyword="

# 全局浏览器实例（单例）
_browser = None
_playwright = None
_lock = asyncio.Lock()


# ── 工具函数 ──────────────────────────────────────────

def _clean(text: str) -> str:
    """清理多余空白和特殊字符"""
    return re.sub(r'\s+', ' ', text or '').strip()


def _extract_ratio(text: str) -> Optional[float]:
    """从文本中提取持股比例百分数"""
    m = re.search(r'(\d+\.?\d*)\s*%', text)
    return float(m.group(1)) if m else None


def _extract_credit_code(text: str) -> Optional[str]:
    """从文本中提取18位统一社会信用代码"""
    m = re.search(r'[0-9A-Z]{18}', text)
    return m.group() if m else None


# ── 浏览器管理 ───────────────────────────────────────

async def _get_browser():
    """获取/创建全局 chromium 实例"""
    global _browser, _playwright
    async with _lock:
        if _browser is None or not _browser.is_connected():
            from playwright.async_api import async_playwright
            _playwright = await async_playwright().start()
            _browser = await _playwright.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--disable-gpu',
                    '--lang=zh-CN',
                ],
            )
            logger.info("Playwright chromium launched")
    return _browser


async def _new_context(session_file: str):
    """创建浏览器上下文，尽量加载已有 session"""
    browser = await _get_browser()
    storage_state = None
    if os.path.exists(session_file):
        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                storage_state = json.load(f)
            logger.info("Loaded QCC session from %s", session_file)
        except Exception as e:
            logger.warning("Failed to load session: %s", e)

    kwargs = {
        "viewport": {"width": 1440, "height": 900},
        "user_agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai",
        "extra_http_headers": {"Accept-Language": "zh-CN,zh;q=0.9"},
    }
    if storage_state:
        kwargs["storage_state"] = storage_state

    return await browser.new_context(**kwargs)


async def _save_session(context, session_file: str):
    """保存 session 到文件供下次复用"""
    try:
        state = await context.storage_state()
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        logger.info("QCC session saved → %s", session_file)
    except Exception as e:
        logger.warning("Failed to save session: %s", e)


# ── 登录 ──────────────────────────────────────────────

async def _check_login(page) -> bool:
    """检查当前 session 是否有效（访问个人中心页判断）"""
    try:
        await page.goto(f"{QCC_BASE}/user_info", wait_until="networkidle", timeout=15000)
        return "login" not in page.url
    except Exception:
        return False


async def _login(page, username: str, password: str) -> bool:
    """
    执行账号密码登录（基于真实页面探测结果）。

    qcc.com 真实 selector（探测于 2026-05）：
    - 密码登录 tab:  .qcc-login-phone-tabs-item:has-text("密码登录")
    - 账号输入框:    input[placeholder="请输入手机号码/用户名"]
    - 密码输入框:    input[type="password"]
    - 登录按钮:      .qccd-btn-primary / button:has-text("登录")
    """
    logger.info("Logging in to QCC: %s", username)
    try:
        await page.goto(QCC_LOGIN_URL, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(2)

        # ── 切换到「密码登录」tab ──
        tab_sel = '.qcc-login-phone-tabs-item:has-text("密码登录")'
        try:
            tab = page.locator(tab_sel).first
            if await tab.is_visible(timeout=3000):
                await tab.click()
                await asyncio.sleep(1)
                logger.info("Switched to password login tab")
        except Exception:
            logger.warning("Password tab not found, trying fallback selectors")
            for sel in ['text=密码登录', '[data-type="pwd"]', 'li:has-text("密码登录")']:
                try:
                    el = page.locator(sel).first
                    if await el.is_visible(timeout=1500):
                        await el.click()
                        await asyncio.sleep(0.8)
                        break
                except Exception:
                    continue

        # ── 填写账号（密码 tab 的账号框） ──
        # 根据探测：class 包含 qcc-log 的 input 是密码 tab 的账号输入
        user_selectors = [
            'input[placeholder="请输入手机号码/用户名"]',
            'input.qcc-log',
            'input.qcc-login-quick-login-phone.qcc-log',
        ]
        username_filled = False
        for sel in user_selectors:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.click()
                    await el.fill(username)
                    username_filled = True
                    logger.info("Filled username with: %s", sel)
                    break
            except Exception:
                continue

        if not username_filled:
            logger.error("Cannot find username input field")
            return False

        # ── 填写密码 ──
        try:
            pwd_el = page.locator('input[type="password"]').first
            await pwd_el.click()
            await pwd_el.fill(password)
            logger.info("Filled password")
        except Exception as e:
            logger.error("Cannot fill password: %s", e)
            return False

        await asyncio.sleep(0.5)

        # ── 点击登录按钮 ──
        # 真实按钮 text="立即登录" class=qccd-btn-primary qccd-btn-lg qccd-btn-block
        submit_selectors = [
            'button:has-text("立即登录")',
            '.qccd-btn-lg.qccd-btn-primary',
            '.qccd-btn-primary:has-text("登录")',
            'button:has-text("登录")',
            'button[type="submit"]',
        ]
        submitted = False
        for sel in submit_selectors:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.click()
                    submitted = True
                    logger.info("Clicked login button: %s", sel)
                    break
            except Exception:
                continue

        if not submitted:
            logger.warning("Login button not found, trying keyboard Enter")
            await page.keyboard.press("Enter")

        # ── 等待登录成功，最多 30 秒 ──
        # qcc.com 使用极验 GeeTest 验证码，headless 模式无法自动处理
        # 首次须在有头模式下手动完成，之后 session 自动复用
        try:
            await page.wait_for_url(
                lambda url: "login" not in url.lower() and "weblogin" not in url.lower(),
                timeout=30000,
            )
        except Exception:
            await asyncio.sleep(5)
            current_url = page.url
            if "login" in current_url.lower():
                logger.error("Login timeout (GeeTest captcha?). URL: %s", current_url)
                return False

        await asyncio.sleep(1.5)
        logger.info("Login success. Current URL: %s", page.url)
        return True

    except Exception as e:
        logger.error("Login failed: %s", e)
        return False


async def _ensure_logged_in(page, context, username: str, password: str, session_file: str):
    """确保已登录，失败则重新登录并保存 session"""
    if not await _check_login(page):
        success = await _login(page, username, password)
        if not success:
            raise RuntimeError("企查查登录失败，请检查账号密码")
        await _save_session(context, session_file)


# ── 搜索公司 ─────────────────────────────────────────

async def search_company(
    name: str,
    username: str,
    password: str,
    session_file: str,
) -> list[dict]:
    """
    搜索公司，返回候选列表。
    格式：[{"name": "公司全称", "area": "省份", "url": "详情页URL"}, ...]
    """
    context = await _new_context(session_file)
    page = await context.new_page()
    try:
        await _ensure_logged_in(page, context, username, password, session_file)

        url = f"{QCC_SEARCH_URL}{name}"
        logger.info("Search URL: %s", url)
        await page.goto(url, wait_until="networkidle", timeout=25000)
        await asyncio.sleep(2)

        # 若跳回登录页，重新登录
        if "login" in page.url:
            await _login(page, username, password)
            await _save_session(context, session_file)
            await page.goto(url, wait_until="networkidle", timeout=25000)
            await asyncio.sleep(2)

        return await _parse_search_results(page)

    finally:
        await page.close()
        await context.close()


async def _parse_search_results(page) -> list[dict]:
    """解析 qcc.com 搜索结果页，提取候选公司列表"""
    results = []

    # qcc.com 搜索结果：公司名在带 /firm/ 链接的 <a> 标签中
    # 结构类似：<a href="/firm/xxxx.html">公司名</a>
    firm_links = await page.locator('a[href*="/firm/"]').all()

    seen = set()
    for link in firm_links:
        try:
            href = await link.get_attribute('href') or ''
            text = _clean(await link.inner_text())

            # 过滤：必须是公司名称（含"有限""集团""公司"等关键词）
            if not text or len(text) < 4:
                continue
            if not any(k in text for k in ['有限', '公司', '集团', '企业', '合伙', '事务所']):
                continue
            if text in seen:
                continue
            seen.add(text)

            # 补全 URL
            full_url = href if href.startswith('http') else f"{QCC_BASE}{href}"

            # 尝试获取地区（通常在同一行的相邻元素）
            area = ''
            try:
                parent = page.locator(f'a[href="{href}"]').locator('xpath=..').first
                parent_text = _clean(await parent.inner_text())
                # 去除公司名称，剩余可能包含省份
                area_candidate = parent_text.replace(text, '').strip()
                if area_candidate and len(area_candidate) < 10:
                    area = area_candidate
            except Exception:
                pass

            results.append({"name": text, "area": area, "url": full_url})

            if len(results) >= 10:
                break
        except Exception:
            continue

    logger.info("Search returned %d results", len(results))
    return results


# ── 获取公司详情 ──────────────────────────────────────

async def get_company_detail(
    company_name: str,
    username: str,
    password: str,
    session_file: str,
    detail_url: Optional[str] = None,
) -> dict:
    """
    获取公司详情。
    优先使用 detail_url（搜索结果中已知），否则通过搜索再进入。

    返回：
    {
      "company_name": str,
      "unified_credit_code": str | None,
      "registered_address": str | None,
      "registered_capital": str | None,
      "legal_person_name": str | None,
      "business_scope": str | None,
      "shareholders": [{"name": str, "ratio": float|None, "is_legal_person": bool}]
    }
    """
    context = await _new_context(session_file)
    page = await context.new_page()
    try:
        await _ensure_logged_in(page, context, username, password, session_file)

        if not detail_url:
            # 先搜索，找到对应公司的详情 URL
            results = await _parse_search_results(page)
            for r in results:
                if r['name'] == company_name or company_name in r['name']:
                    detail_url = r['url']
                    break
            if not detail_url:
                # 直接访问搜索页，点第一个结果
                await page.goto(f"{QCC_SEARCH_URL}{company_name}", wait_until="networkidle", timeout=25000)
                await asyncio.sleep(2)
                link = page.locator(f'a[href*="/firm/"]:has-text("{company_name}")').first
                if not await link.count():
                    link = page.locator('a[href*="/firm/"]').first
                detail_url = await link.get_attribute('href')
                if detail_url and not detail_url.startswith('http'):
                    detail_url = f"{QCC_BASE}{detail_url}"

        if not detail_url:
            raise RuntimeError(f"未找到公司「{company_name}」的详情页链接")

        logger.info("Navigating to detail: %s", detail_url)

        # 直接在当前 page 导航到详情页
        await page.goto(detail_url, wait_until="networkidle", timeout=25000)
        await asyncio.sleep(3)

        return await _scrape_detail(page, company_name)

    finally:
        await page.close()
        await context.close()


async def _scrape_detail(page, company_name: str) -> dict:
    """
    从 qcc.com 公司详情页抓取工商信息。

    qcc.com 详情页结构（根据示例页面分析）：
    - 工商信息区：使用 <table> 或 <div> 的 label+value 结构
    - 字段标签是纯文字，如「统一社会信用代码」「注册地址」等
    - 股东信息在「主要人员」或「股东信息」section 的 table 中
    """
    result = {
        "company_name": company_name,
        "unified_credit_code": None,
        "registered_address": None,
        "registered_capital": None,
        "legal_person_name": None,
        "business_scope": None,
        "shareholders": [],
    }

    # ── 方法一：解析所有 <tr> 行，识别 label-value 对 ──
    await _parse_by_table_rows(page, result)

    # ── 方法二：若 table 方式未能获取，尝试 XPath 兄弟节点 ──
    if not result['unified_credit_code']:
        await _parse_by_xpath(page, result)

    # ── 方法三：全文搜索 ──
    if not result['unified_credit_code']:
        await _parse_by_fulltext(page, result)

    # ── 股东/主要人员 ──
    result['shareholders'] = await _scrape_shareholders(page)

    logger.info(
        "Detail scraped: code=%s addr=%s capital=%s legal=%s shareholders=%d",
        result['unified_credit_code'],
        result['registered_address'],
        result['registered_capital'],
        result['legal_person_name'],
        len(result['shareholders']),
    )
    return result


async def _parse_by_table_rows(page, result: dict):
    """通过遍历 <tr> 行解析 label-value"""
    try:
        rows = await page.locator('table tr').all()
        for row in rows:
            cells = await row.locator('th, td').all()
            if len(cells) < 2:
                continue
            texts = [_clean(await c.inner_text()) for c in cells]

            for i, label in enumerate(texts):
                val = texts[i + 1] if i + 1 < len(texts) else ''
                _fill_field(result, label, val)
    except Exception as e:
        logger.debug("parse_by_table_rows: %s", e)


async def _parse_by_xpath(page, result: dict):
    """
    通过 XPath 定位标签文字后取兄弟/父级值。
    适用于 div-based layout（非 table）。
    """
    field_map = {
        '统一社会信用代码': 'unified_credit_code',
        '注册地址': 'registered_address',
        '企业地址': 'registered_address',
        '注册资本': 'registered_capital',
        '法定代表人': 'legal_person_name',
        '法人代表': 'legal_person_name',
        '经营范围': 'business_scope',
    }
    for label_text, field in field_map.items():
        if result[field]:
            continue
        try:
            # 找到包含该文字的最小元素
            el = page.locator(f'*:has-text("{label_text}")').last
            # 取其父元素的文字，去掉 label 部分
            parent_text = _clean(await el.locator('xpath=..').inner_text())
            val = parent_text.replace(label_text, '').replace('：', '').replace(':', '').strip()
            if val and len(val) > 0:
                _fill_field_direct(result, field, val)
        except Exception:
            continue


async def _parse_by_fulltext(page, result: dict):
    """最后手段：抓取全文，用正则提取关键字段"""
    try:
        body_text = _clean(await page.locator('body').inner_text())

        # 信用代码：18位字母数字
        if not result['unified_credit_code']:
            m = re.search(r'统一社会信用代码[：:\s]*([0-9A-Z]{18})', body_text)
            if m:
                result['unified_credit_code'] = m.group(1)

        # 注册资本
        if not result['registered_capital']:
            m = re.search(r'注册资本[：:\s]*([^\n]{3,30})', body_text)
            if m:
                result['registered_capital'] = m.group(1).strip()

        # 法定代表人
        if not result['legal_person_name']:
            m = re.search(r'法定代表人[：:\s]*([^\n\s]{2,10})', body_text)
            if m:
                result['legal_person_name'] = m.group(1).strip()

    except Exception as e:
        logger.debug("parse_by_fulltext: %s", e)


def _fill_field(result: dict, label: str, val: str):
    """根据 label 文字填入对应字段"""
    label = label.strip('：: ')
    if '统一社会信用代码' in label:
        code = _extract_credit_code(val)
        if code:
            result['unified_credit_code'] = code
    elif '注册地址' in label or '企业地址' in label:
        if val and len(val) > 3:
            result['registered_address'] = val
    elif '注册资本' in label:
        if val:
            result['registered_capital'] = val
    elif '法定代表人' in label or '法人代表' in label:
        # 去掉可能跟在后面的职位描述
        name = val.split()[0] if val else ''
        if name and len(name) >= 2:
            result['legal_person_name'] = name
    elif '经营范围' in label:
        if val and len(val) > 5:
            result['business_scope'] = val[:500]


def _fill_field_direct(result: dict, field: str, val: str):
    """直接按字段名填入（xpath 解析路径）"""
    if field == 'unified_credit_code':
        code = _extract_credit_code(val)
        if code:
            result[field] = code
    elif field == 'legal_person_name':
        name = val.split()[0] if val else ''
        if name and len(name) >= 2:
            result[field] = name
    elif field == 'business_scope':
        result[field] = val[:500]
    else:
        if val and len(val) > 1:
            result[field] = val


# ── 股东信息 ─────────────────────────────────────────

async def _scrape_shareholders(page) -> list[dict]:
    """
    抓取股东/主要人员信息。
    qcc.com 股东信息通常在「股东信息」section 下的 table，
    列：姓名 | 认缴出资额 | 认缴出资比例 | 出资方式 | 认缴出资日期
    """
    shareholders = []
    try:
        # 尝试点击「股东信息」section（有些需要展开）
        for sel in ['text=股东信息', 'text=股权结构', '[id*="shareholder"]', '[class*="shareholder"]']:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=2000):
                    await el.scroll_into_view_if_needed()
                    await asyncio.sleep(0.5)
                    break
            except Exception:
                continue

        # 找包含股东信息的 table
        # qcc.com 股东 table 通常在含「股东」文字的 section 下
        candidate_selectors = [
            # 在「股东信息」标题附近的 table
            'section:has-text("股东信息") table tbody tr',
            'div:has-text("股东信息") ~ * table tbody tr',
            '[class*="shareholder"] table tbody tr',
            '[id*="shareholder"] table tbody tr',
            # 含「认缴」的 table（股东认缴信息）
            'table:has(th:has-text("认缴")) tbody tr',
            'table:has(td:has-text("认缴")) tr',
            # 备用：主要人员
            'section:has-text("主要人员") table tbody tr',
            '[class*="member"] table tbody tr',
        ]

        rows = None
        for sel in candidate_selectors:
            try:
                els = page.locator(sel)
                cnt = await els.count()
                if cnt > 0:
                    rows = els
                    logger.info("Shareholder rows found with: %s (%d rows)", sel, cnt)
                    break
            except Exception:
                continue

        if rows is None:
            logger.warning("No shareholder table found")
            return shareholders

        count = await rows.count()
        for i in range(min(count, 30)):
            try:
                row = rows.nth(i)
                cells = await row.locator('td').all()
                if len(cells) < 1:
                    continue

                # 第1列：股东名称
                name = _clean(await cells[0].inner_text())

                # 去掉链接标签、序号行
                if not name or len(name) < 2:
                    continue
                if any(k in name for k in ['股东', '姓名', '名称', '出资人', '序号']):
                    continue

                # 持股比例：通常在第3列或最后一列含 %
                ratio = None
                for cell in cells[1:]:
                    cell_text = _clean(await cell.inner_text())
                    r = _extract_ratio(cell_text)
                    if r is not None:
                        ratio = r
                        break

                shareholders.append({
                    "name": name,
                    "ratio": ratio,
                    "is_legal_person": False,  # 后续可与 legal_person_name 对比标记
                })
            except Exception as e:
                logger.debug("Parse shareholder row %d: %s", i, e)

    except Exception as e:
        logger.error("Scrape shareholders: %s", e)

    return shareholders


# ── 关闭资源 ─────────────────────────────────────────

async def shutdown():
    """应用退出时关闭浏览器"""
    global _browser, _playwright
    if _browser:
        await _browser.close()
        _browser = None
    if _playwright:
        await _playwright.stop()
        _playwright = None
    logger.info("Playwright shutdown complete")
