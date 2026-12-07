# =====================================================================
#  Image Flask (API + Web Admin) untuk Notification App.
#  Dipakai oleh docker-compose.yml pada service "api".
#  File .env dan service-account.json tidak ikut masuk image.
# =====================================================================
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    TZ=Asia/Jakarta

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["python", "run.py"]
