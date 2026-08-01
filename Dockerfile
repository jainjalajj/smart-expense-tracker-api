# syntax=docker/dockerfile:1

# Use the slim Python 3.12 base image to keep the image small
FROM python:3.12-slim

# Set a working directory inside the container
WORKDIR /app

# Install dependencies first (separate layer so Docker can cache it)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY src/ ./src/

# Create a non-root user and hand over ownership of /app before switching.
# chown must run after COPY (so the files exist) and before USER (while still root).
# Without chown, appuser can't write expenses.json and every POST/DELETE returns 500.
RUN adduser --disabled-password --no-create-home appuser \
    && chown -R appuser:appuser /app

USER appuser

# Expose the port uvicorn will bind to
EXPOSE 8000

# Run the API
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
