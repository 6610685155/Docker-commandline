FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy **all project files**
COPY . .

# Optional: Add project root to PYTHONPATH
ENV PYTHONPATH=/app:$PYTHONPATH

# Run CLI
ENTRYPOINT ["python", "cli.py"]