FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY Backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY Backend /app/Backend

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "Backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]

