
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Backend és webes felület
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# FastAPI port
EXPOSE 8000

# Alkalmazás indítása
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
