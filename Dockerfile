# Phase 10.4 — Docker deployment.
# Uses Microsoft's official Playwright image which bundles all browser
# dependencies, avoiding the need to install dozens of system libraries.
FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data logs

# Default: run the scheduler daemon (Phase 7.2 Option B).
# Override with `docker run ... python main.py` for a single one-off run.
CMD ["python", "scheduler.py"]
