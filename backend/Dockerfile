# Backend Dockerfile for HVAC Predictive Maintenance System
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY backend/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ .

# Copy core pipeline modules from parent directory
COPY config.py /home/claude/config.py
COPY data_pipeline.py /home/claude/data_pipeline.py
COPY model.py /home/claude/model.py
COPY training_pipeline.py /home/claude/training_pipeline.py
COPY forecasting_pipeline.py /home/claude/forecasting_pipeline.py
COPY utils.py /home/claude/utils.py

# Create necessary directories
RUN mkdir -p /app/uploads /app/models /app/logs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/home/claude:$PYTHONPATH

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
