FROM python:3.12-slim
WORKDIR /app
COPY docker_files/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . . 
ENV PYTHONPATH=/app:/app/main_files
ENV PYTHONUNBUFFERED=1
WORKDIR /app/main_files
CMD ["python", "main.py"]