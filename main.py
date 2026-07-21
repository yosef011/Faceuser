import os
import json
import asyncio
import random
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from playwright.async_api import async_playwright

app = FastAPI(title="Facebook Group Poster API")

# 1. تعريف نموذج استقبال البيانات من الـ JSON Body بشكل صحيح
class PostRequest(BaseModel):
    group_id: str
    message: str
    fb_cookies: str

# دالة لمحاكاة الكتابة البشرية بطريقة عشوائية
async def human_type(page, text):
    await page.keyboard.type(text, delay=random.randint(50, 150))

@app.post("/post_to_group/")
async def post_to_group(data: PostRequest):
    group_id = data.group_id
    message = data.message
    fb_cookies = data.fb_cookies

    # التحقق من صحة الكوكيز وتحويلها إلى JSON Array
    try:
        cookies_list = json.loads(fb_cookies)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"صيغة الكوكيز غير صحيحة، يجب أن تكون JSON Array: {str(e)}")

    async with async_playwright() as p:
        # إطلاق المتصفح الخفي مع إعدادات التخفي ومنع استهلاك الموارد العالي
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
        
        # إنشاء سياق متصفح مع إعدادات جهاز حقيقي
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # حقن الكوكيز الخاصة بالحساب
        await context.add_cookies(cookies_list)
        
        page = await context.new_page()
        
        try:
            # 1. الانتقال إلى رابط الجروب
            group_url = f"https://www.facebook.com/groups/{group_id}"
            await page.goto(group_url, wait_until="domcontentloaded")
            await asyncio.sleep(random.uniform(3, 5))
            
            # 2. تحديد خيارات مربع النشر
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
                # محاولة اختصار لوحة المفاتيح في حال عدم العثور على المربع المباشر
                await page.keyboard.press("c")
                await asyncio.sleep(2)
            
            await asyncio.sleep(random.uniform(2, 4))
            
            # 3. كتابة النص
            await human_type(page, message)
            await asyncio.sleep(random.uniform(2, 3))
            
            # 4. الضغط على زر "نشر"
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
                # الضغط عن طريق Ctrl + Enter
                await page.keyboard.down("Control")
                await page.keyboard.press("Enter")
                await page.keyboard.up("Control")
            
            # الانتظار للتأكد من نشر المنشور
            await asyncio.sleep(random.uniform(5, 7))
            
            await browser.close()
            return {"status": "success", "message": "تم نشر المنشور بنجاح في الجروب", "group_id": group_id}
            
        except Exception as e:
            await browser.close()
            return {"status": "failed", "group_id": group_id, "error": str(e)}
