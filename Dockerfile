# SentinelTrap AI — Shared Sovereign Local Container Image (FastAPI + Streamlit)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy application source & synthetic data
COPY backend/ ./backend/
COPY dashboard/ ./dashboard/
COPY social_bots/ ./social_bots/
COPY telegram_bot/ ./telegram_bot/
COPY data/ ./data/
COPY .streamlit/ ./.streamlit/
COPY start.sh ./start.sh

RUN chmod +x /app/start.sh && mkdir -p /app/data /app/exports

EXPOSE 8000 8501

# Render runs start.sh (linked FastAPI internal :8000 + Streamlit public $PORT).
# docker-compose.yml overrides command: to run backend and dashboard as separate services.
CMD ["/app/start.sh"]
