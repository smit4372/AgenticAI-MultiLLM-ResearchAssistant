FROM python:3.14.7-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY agents ./agents
COPY core ./core
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini main.py ./

RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/outputs && chown appuser /app/outputs
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]