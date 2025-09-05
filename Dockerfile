FROM python:3.11-slim

# Install system dependencies for Playwright/Chromium
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl wget unzip fonts-liberation libnss3 libxkbcommon0 libxcomposite1 \
    libxrandr2 libxdamage1 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxshmfence1 libasound2 libgbm1 libpango-1.0-0 libpangocairo-1.0-0 \
    libx11-xcb1 libgtk-3-0 ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    python -m playwright install --with-deps chromium

# Copy the rest of the app
COPY . .

ENV PYTHONUNBUFFERED=1

# Start FastAPI app with Gunicorn + Uvicorn worker
CMD ["gunicorn", "-w", "2", "-k", "uvicorn.workers.UvicornWorker]()

