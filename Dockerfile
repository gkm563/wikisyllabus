# syntax=docker/dockerfile:1
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Create non-privileged system user for Wikimedia Toolforge & security compliance
RUN groupadd -r wikisyllabus && useradd -r -g wikisyllabus -d /app -s /sbin/nologin wikisyllabus

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY core/ core/
COPY static/ static/
COPY app.py .
COPY test_wikisyllabus.py .

# Change ownership to non-root user
RUN chown -R wikisyllabus:wikisyllabus /app

USER wikisyllabus

# Expose HTTP port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

# Launch application
CMD ["python", "app.py"]
