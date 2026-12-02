FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt psycopg2-binary==2.9.10
COPY app ./app
COPY tests ./tests
# Legacy samples and the modernized reference are mounted from the repo
# for discovery; in Compose they are baked in via build context below.
COPY .. /workspace
ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
