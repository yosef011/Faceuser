import os
import asyncio
import random
from fastapi import FastAPI, HTTPException
from playwright.async_api import async_playwright

app = FastAPI(title="Facebook Group Poster API")

# استدعاء الرابط من بيئة العمل لو حابب
PORT = int(os.getenv("PORT", 8000))

# دالة محاكاة الكتابة البشرية (تكتب حرف حرف ببطء عشوائي)
async def human_type(element, text):
    for char in text:
        await element.type(char)
        await asyncio.sleep(random.uniform(0.05, 0.2))  # تأخير عشوائي بين الحروف

# مسار إرسال البوست للجروب
@app.post("/post_to_group/")
async def post_to_group(group_id: str, message: str, fb_cookies: str):
    """
    group_id: ايدي الجروب أو اسم الجروب في الرابط (مثال: 1234567890 أو group_name)
    message: نص المنشور
    fb_cookies: ملف الكوكيز الخاص بالفيسبوك بصيغة Netscape أو JSON كـ string
    """
    
    # تحويل الكوكيز النصية إلى قائمة يفهمها المتصفح
    # (العميل هيجيب الكوكيز بـ Extension من متصفحه الحقيقي)
    try:
        import json
        cookies_list = json.loads(fb_cookies)
    except Exception:
        raise HTTPException(status_code=400, detail="صيغة الكوكيز غير صحيحة، يجب أن تكون JSON Array")

    async with async_playwright() as p:
        # تشغيل متصفح خفي (Headless) مع إعدادات تخفي إضافية
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox"
            ]
        )
        
        # إنشاء سياق متصفح بمقاس شاشة طبيعي ومحاكاة جهاز حقيقي
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # حقن الكوكيز لتخطي صفحة تسجيل الدخول والـ OTP
        await context.add_cookies(cookies_list)
        
        page = await context.new_page()
        
        try:
            # 1. الذهاب لصفحة الجروب مباشرة
            group_url = f"https://www.facebook.com/groups/{group_id}"
            await page.goto(group_url, wait_until="domcontentloaded")
            await asyncio.sleep(random.uniform(3, 5))  # وقت عشوائي كأنك بتتفرج على الجروب
            
            # 2. البحث عن خانة كتابة منشور جديد (تختلف الكلاسات في فيسبوك، لذا نبحث بالنص المكتوب)
            # بنحاول نضغط على "Write something..." أو "إنشاء منشور عام..."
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
                # محاولة الضغط البديلة لو المربع الأساسي مش ظاهر
                await page.keyboard.press("c") # اختصار عمل بوست في فيسبوك أحياناً
                await asyncio.sleep(2)
            
            await asyncio.sleep(random.uniform(2, 4))
            
            # 3. الكتابة داخل الصندوق النشط حالياً
            # بنحاكي الكتابة البشرية حرف حرف
            await page.keyboard.type(message, delay=100) 
            await asyncio.sleep(random.uniform(2, 3))
            
            # 4. الضغط على زر "نشر" (Post)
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
                # محاولة الضغط عبر الاختصارات (Ctrl + Enter) لإرسال البوست
                await page.keyboard.down("Control")
                await page.keyboard.press("Enter")
                await page.keyboard.up("Control")
            
            # الانتظار للتأكد من رفع البوست بالكامل قبل قفل المتصفح
            await asyncio.sleep(random.uniform(5, 7))
            
            await browser.close()
            return {"status": "success", "message": "تم نشر المنشور بنجاح في الجروب", "group_id": group_id}
            
        except Exception as e:
            await browser.close()
            # بنرجع النجاح لـ n8n برضه عشان اللوب يكمل عادي حتى لو فشل النشر في الجروب ده
            return {"status": "failed_but_skipped", "group_id": group_id, "error": str(e)}
  
