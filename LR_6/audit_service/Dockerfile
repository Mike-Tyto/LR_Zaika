FROM python:3.11-slim
WORKDIR /app
COPY audit_service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY audit_service/app ./app
EXPOSE 8003
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
