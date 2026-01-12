FROM python:3.12-alpine

WORKDIR /app

# Copy requirements first for better caching
COPY ./requirements.txt /app/requirements.txt

# Install dependencies
RUN pip install --no-cache-dir --upgrade -r /app/requirements.txt

# Copy application code
COPY . /app/

# Set timezone
ENV TZ=Asia/Kolkata

# Default command (can be overridden by CronJob)
CMD ["python", "/app/crm_sync_report_cron.py"]

