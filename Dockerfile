FROM mcr.microsoft.com/playwright:v1.40.0-jammy

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# تثبيت المتصفحات الخاصة بـ Playwright على السيرفر
RUN playwright install chromium

COPY . .

CMD ["uvicorn", "main.py:app", "--host", "0.0.0.0", "--port", "8080"]
