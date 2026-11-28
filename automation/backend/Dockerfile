FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m jarvis && mkdir /data && chown jarvis /data
COPY . .
USER jarvis
EXPOSE 8000
CMD ["uvicorn", "server:app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--workers", "1"]
