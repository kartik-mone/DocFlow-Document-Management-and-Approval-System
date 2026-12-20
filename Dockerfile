# Start from a small official Python image
FROM python:3.14.2-slim

# Don't create .pyc files; print logs immediately
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# All commands run from this folder inside the container
WORKDIR /code

# Copy requirements first, so Docker caches the install step
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the project code
COPY app ./app
COPY create_admin.py .

# Run as a normal user, not root (safer). uploads/ must be writable
RUN useradd --create-home appuser \
    && mkdir -p uploads \
    && chown -R appuser:appuser /code
USER appuser

EXPOSE 8000

# 0.0.0.0 makes the API reachable from outside the container
CMD ["uvicorn", "app.main:api", "--host", "0.0.0.0", "--port", "8000"]