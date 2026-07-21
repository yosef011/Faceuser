import os
import json
import asyncio
import random
import traceback
from fastapi import FastAPI, HTTPException, Request
from playwright.async_api import async_playwright

app = FastAPI(title="Facebook Group Poster API")

async def human_type(page, text):
    await page.keyboard.type(text, delay=random.randint(50, 150))

@app.post("/post_to_group")
@app.post("/post_to_group/")
async def post_to_group(request: Request):
    try:
        # 1. قراءة بيانات الـ JSON
        try:
            data = await request.json()
        except Exception as body_err:
            return {"status": "error", "phase": "json_parsing", "details": f"فشل قراءة الـ Body: {str(body_err)}"}

        group_id = data.get("group_id")
        message = data.get("message")
        fb_cookies = data.get("fb_cookies")

        if not group_id or not message or not fb_cookies:
            return {"status": "error", "phase": "validation", "details": "إحدى البيانات المطلوبة ناقصة (group_id, message, fb_cookies)"}

        # 2. تحويل البيانات وتجهيز القائمة
        if isinstance(fb_cookies, str):
            try:
                cookies_list = json.loads(fb_cookies)
            except Exception as cookie_err:
                return {"status": "error", "phase": "cookie_parsing", "details": f"صيغة الكوكيز غير صحيحة: {str(cookie_err)}"}
        else:
            cookies_list = fb_cookies

        # 3. تنظيف قيم sameSite وتجهيزها لتناسب متطلبات Playwright
        sanitized_cookies = []
        for cookie in cookies_list:
            c = cookie.copy()
            ss = str(c.get("sameSite", "")).lower()
            if ss in ["no_restriction", "none"]:
                c["sameSite"] = "None"
            elif ss == "lax":
                c["sameSite"] = "Lax"
            elif ss == "strict":
                c["sameSite"] = "Strict"
            else:
                c.pop("sameSite", None)
            
            # إزالة الحقول المنسقة بـ null لمنع أخطاء النوع
            for k in ["expirationDate", "storeId", "partitionKey", "firstPartyDomain"]:
                if k in c and c[k] is None:
                    c.pop(k)
                    
            sanitized_cookies.append(c)

        # 4. تشغيل متصفح Playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--disable-gpu",
                    "--single-process",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-setuid-sandbox",
                    "--disable-blink-features=AutomationControlled"
                ]
            )
            
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            # حقن الكوكيز بعد التجهيز
            await context.add_cookies(sanitized_cookies)
            
            page = await context.new_page()
            
            try:
                group_url = f"https://www.facebook.com/groups/{group_id}"
                await page.goto(group_url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(random.uniform(3, 5))
                
                # البحث عن مربع النشر
                post_box_selectors = [
                    'xpath=//span[contains(text(), "Write something")]',
                    'xpath=//span[contains(text(), "إنشاء منشور عام")]',
                    'xpath=//div[contains(text(), "Create a public post")]',
                    'text="Write something..."',
                    'text="إنشاء منشور عام..."'
                ]
                
                clicked = False
                for selector in post_box_selectors:
                    try:
                        if await page.is_visible(selector):
                            await page.click(selector)
                            clicked = True
                            break
                    except Exception:
                        continue
                
                if not clicked:
                    await page.keyboard.press("c")
                    await asyncio.sleep(2)
                
                await asyncio.sleep(random.uniform(2, 4))
                await human_type(page, message)
                await asyncio.sleep(random.uniform(2, 3))
                
                # البحث عن زر النشر
                post_button_selectors = [
                    'xpath=//div[@aria-label="Post" or @aria-label="نشر"]',
                    'text="Post"',
                    'text="نشر"'
                ]
                
                posted = False
                for selector in post_button_selectors:
                    try:
                        if await page.is_enabled(selector):
                            await page.click(selector)
                            posted = True
                            break
                    except Exception:
                        continue
                
                if not posted:
                    await page.keyboard.down("Control")
                    await page.keyboard.press("Enter")
                    await page.keyboard.up("Control")
                
                await asyncio.sleep(random.uniform(5, 7))
                await browser.close()
                return {"status": "success", "message": "تم نشر المنشور بنجاح", "group_id": group_id}
                
            except Exception as execution_err:
                await browser.close()
                return {"status": "error", "phase": "browser_execution", "details": str(execution_err)}

    except Exception as general_err:
        return {
            "status": "error",
            "phase": "unhandled_exception",
            "details": str(general_err),
            "traceback": traceback.format_exc()
        }
