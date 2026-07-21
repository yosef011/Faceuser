# استخدام الصورة الرسمية لـ Playwright الخاصة بـ Python
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

WORKDIR /app

# نسخ ملف المطلبينات وتثبيتها
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# تثبيت متصفح chromium فقط
RUN playwright install chromium

# نسخ باقي ملفات المشروع
COPY . .

# تشغيل السيرفر على البورت المحدد من Railway
CMD sh -c "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"
