# Production Deployment Guide

This guide provides instructions for deploying the HVAC Predictive Maintenance System in a production environment.

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Database Setup](#database-setup)
3. [Environment Configuration](#environment-configuration)
4. [Model Training in Production](#model-training-in-production)
5. [Real-time Inference Service](#real-time-inference-service)
6. [Monitoring and Alerting](#monitoring-and-alerting)
7. [Scaling Considerations](#scaling-considerations)
8. [Security Best Practices](#security-best-practices)

## System Requirements

### Hardware
- **CPU**: 8+ cores recommended
- **RAM**: 16GB minimum, 32GB recommended
- **GPU**: NVIDIA GPU with 8GB+ VRAM (optional but recommended)
- **Storage**: 100GB+ for models, logs, and data

### Software
- **OS**: Ubuntu 20.04 LTS or later
- **Python**: 3.10 or 3.11
- **CUDA**: 11.8+ (if using GPU)
- **PostgreSQL**: 13+ (for data storage)

## Database Setup

### 1. Install PostgreSQL

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
```

### 2. Create Database and Table

```sql
-- Connect to PostgreSQL
sudo -u postgres psql

-- Create database
CREATE DATABASE hvac_sensor_data;

-- Connect to database
\c hvac_sensor_data

-- Create table
CREATE TABLE sensor_readings (
    id SERIAL PRIMARY KEY,
    TransactionTime TIMESTAMP NOT NULL,
    Value FLOAT NOT NULL,
    sensor_id VARCHAR(50),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indices for performance
CREATE INDEX idx_transaction_time ON sensor_readings(TransactionTime);
CREATE INDEX idx_sensor_id ON sensor_readings(sensor_id);

-- Create user for application
CREATE USER hvac_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE hvac_sensor_data TO hvac_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO hvac_user;
```

### 3. Configure Database Connection

Edit `config.py`:

```python
@dataclass
class DatabaseConfig:
    host: str = "localhost"  # or your database server IP
    port: int = 5432
    database: str = "hvac_sensor_data"
    user: str = "hvac_user"
    password: str = os.getenv("DB_PASSWORD", "your_secure_password")
    table_name: str = "sensor_readings"
```

## Environment Configuration

### 1. Create Environment File

Create `.env` file:

```bash
# Database
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432

# Application
LOG_LEVEL=INFO
RANDOM_SEED=42
USE_GPU=true

# Model
MODEL_DIR=/var/lib/hvac-maintenance/models
DATA_DIR=/var/lib/hvac-maintenance/data
RESULTS_DIR=/var/lib/hvac-maintenance/results

# API (if deploying REST API)
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4
```

### 2. Load Environment Variables

Add to your Python code:

```python
from dotenv import load_dotenv
import os

load_dotenv()

# Update config with environment variables
config.database.password = os.getenv("DB_PASSWORD")
config.database.host = os.getenv("DB_HOST", "localhost")
```

## Model Training in Production

### 1. Scheduled Training Script

Create `scheduled_training.py`:

```python
"""
Scheduled model retraining script
Run daily/weekly to keep model up-to-date
"""
import schedule
import time
from datetime import datetime, timedelta
from config import Config
from data_pipeline import DataPipeline
from training_pipeline import TrainingPipeline
from utils import setup_logging, set_random_seeds

def train_model():
    """Train model with latest data"""
    config = Config()
    logger = setup_logging(config.log_dir, "INFO")
    
    logger.info("Starting scheduled model training...")
    
    # Load last 6 months of data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=180)
    
    # Data pipeline
    data_pipeline = DataPipeline(config)
    data_splits = data_pipeline.run_pipeline(
        data_source='sql',
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d')
    )
    
    # Training
    training_pipeline = TrainingPipeline(config)
    model, metrics = training_pipeline.run_full_training_pipeline(
        data_splits=data_splits,
        tune_hyperparameters=False  # Tune only monthly
    )
    
    logger.info(f"Training completed. RMSE: {metrics['RMSE']:.4f}")
    
    # Model validation - only deploy if better than threshold
    if metrics['RMSE'] < 2.0 and metrics['R2'] > 0.7:
        # Copy to production model location
        import shutil
        shutil.copy(
            f"models/final_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.h5",
            "/var/lib/hvac-maintenance/models/production_model.h5"
        )
        logger.info("Model deployed to production")
    else:
        logger.warning("Model performance below threshold. Not deploying.")

# Schedule training
schedule.every().day.at("02:00").do(train_model)  # Run at 2 AM daily

# Run scheduler
while True:
    schedule.run_pending()
    time.sleep(60)
```

### 2. Run as Systemd Service

Create `/etc/systemd/system/hvac-training.service`:

```ini
[Unit]
Description=HVAC Predictive Maintenance Training Service
After=network.target postgresql.service

[Service]
Type=simple
User=hvac-user
WorkingDirectory=/opt/hvac-maintenance
Environment="PATH=/opt/hvac-maintenance/venv/bin"
ExecStart=/opt/hvac-maintenance/venv/bin/python scheduled_training.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable hvac-training
sudo systemctl start hvac-training
sudo systemctl status hvac-training
```

## Real-time Inference Service

### 1. Create FastAPI Service

Create `api_service.py`:

```python
"""
FastAPI service for real-time predictions
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import pandas as pd
import numpy as np
from datetime import datetime

from config import Config
from forecasting_pipeline import ForecastingPipeline
from utils import setup_logging

# Initialize
app = FastAPI(title="HVAC Predictive Maintenance API")
config = Config()
logger = setup_logging(config.log_dir, "INFO")

# Load model at startup
forecasting_pipeline = ForecastingPipeline(config)
forecasting_pipeline.load_model("/var/lib/hvac-maintenance/models/production_model.h5")
forecasting_pipeline.load_data_pipeline(
    "/var/lib/hvac-maintenance/models/scaler.pkl",
    "/var/lib/hvac-maintenance/models/feature_columns.txt"
)

# Request/Response models
class SensorReading(BaseModel):
    timestamp: datetime
    value: float

class PredictionRequest(BaseModel):
    readings: List[SensorReading]

class PredictionResponse(BaseModel):
    timestamp: datetime
    prediction: float
    lower_bound: float
    upper_bound: float
    is_anomaly: bool

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "model_loaded": forecasting_pipeline.model is not None}

@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    """Make prediction from sensor readings"""
    try:
        # Convert to DataFrame
        df = pd.DataFrame([
            {'TransactionTime': r.timestamp, 'Value': r.value}
            for r in request.readings
        ])
        
        # Preprocess
        X, timestamps = forecasting_pipeline.preprocess_for_prediction(df)
        
        if len(X) == 0:
            raise HTTPException(status_code=400, detail="Insufficient data for prediction")
        
        # Predict
        pred, lower, upper = forecasting_pipeline.predict_single(X[-1])
        
        # Anomaly detection
        anomaly_mask, _, _ = forecasting_pipeline.detect_anomalies_in_predictions(
            np.array([pred])
        )
        
        return PredictionResponse(
            timestamp=timestamps[-1],
            prediction=float(pred),
            lower_bound=float(lower),
            upper_bound=float(upper),
            is_anomaly=bool(anomaly_mask[0])
        )
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/batch_predict")
def batch_predict(request: PredictionRequest):
    """Batch prediction endpoint"""
    try:
        df = pd.DataFrame([
            {'TransactionTime': r.timestamp, 'Value': r.value}
            for r in request.readings
        ])
        
        X, timestamps = forecasting_pipeline.preprocess_for_prediction(df)
        predictions_df = forecasting_pipeline.predict_batch(X, timestamps)
        
        return predictions_df.to_dict(orient='records')
        
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, workers=4)
```

### 2. Deploy with Gunicorn

Install:
```bash
pip install fastapi uvicorn gunicorn
```

Run:
```bash
gunicorn api_service:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    --access-logfile /var/log/hvac-api/access.log \
    --error-logfile /var/log/hvac-api/error.log
```

### 3. Nginx Reverse Proxy

Create `/etc/nginx/sites-available/hvac-api`:

```nginx
upstream hvac_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name api.hvac-maintenance.example.com;

    location / {
        proxy_pass http://hvac_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
}
```

Enable and reload:
```bash
sudo ln -s /etc/nginx/sites-available/hvac-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Monitoring and Alerting

### 1. Prometheus Metrics

Add to `api_service.py`:

```python
from prometheus_client import Counter, Histogram, generate_latest

# Metrics
prediction_counter = Counter('predictions_total', 'Total predictions')
prediction_duration = Histogram('prediction_duration_seconds', 'Prediction duration')
anomaly_counter = Counter('anomalies_detected_total', 'Total anomalies detected')

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

### 2. Grafana Dashboard

Create dashboard with:
- Prediction rate (predictions/minute)
- Prediction latency (p50, p95, p99)
- Anomaly detection rate
- Model performance metrics
- API error rate

### 3. Alerting Rules

Configure alerts for:
- High anomaly rate (>5%)
- Prediction latency >5s
- API error rate >1%
- Model performance degradation
- Service downtime

## Scaling Considerations

### Horizontal Scaling

1. **Load Balancer**: Use Nginx or AWS ELB
2. **Multiple API Instances**: Run 4-8 gunicorn workers per server
3. **Redis Cache**: Cache predictions for repeated queries

### Vertical Scaling

1. **GPU Acceleration**: Use for batch predictions
2. **Model Optimization**: Convert to TensorFlow Lite or ONNX
3. **Batch Processing**: Group predictions when possible

### Database Optimization

```sql
-- Partition large tables by date
CREATE TABLE sensor_readings_2024_01 PARTITION OF sensor_readings
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

-- Create materialized view for recent data
CREATE MATERIALIZED VIEW recent_readings AS
SELECT * FROM sensor_readings
WHERE TransactionTime > NOW() - INTERVAL '7 days';

CREATE INDEX idx_recent_time ON recent_readings(TransactionTime);

-- Refresh periodically
REFRESH MATERIALIZED VIEW CONCURRENTLY recent_readings;
```

## Security Best Practices

### 1. Authentication

Add JWT authentication:

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt

security = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )

@app.post("/predict")
def predict(request: PredictionRequest, user=Depends(verify_token)):
    # Your prediction code
    pass
```

### 2. Rate Limiting

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/predict")
@limiter.limit("100/minute")
def predict(request: Request, data: PredictionRequest):
    # Your prediction code
    pass
```

### 3. Input Validation

```python
from pydantic import validator, conlist

class PredictionRequest(BaseModel):
    readings: conlist(SensorReading, min_items=24, max_items=1000)
    
    @validator('readings')
    def validate_readings(cls, v):
        # Check for reasonable values
        for reading in v:
            if not (10 <= reading.value <= 40):  # Temperature range
                raise ValueError("Sensor value out of range")
        return v
```

### 4. SSL/TLS

Use Let's Encrypt for HTTPS:

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d api.hvac-maintenance.example.com
```

## Backup and Recovery

### 1. Database Backups

```bash
# Daily backup script
#!/bin/bash
BACKUP_DIR="/var/backups/hvac-db"
DATE=$(date +%Y%m%d_%H%M%S)

pg_dump -U hvac_user hvac_sensor_data | gzip > "$BACKUP_DIR/backup_$DATE.sql.gz"

# Keep only last 30 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete
```

### 2. Model Versioning

```python
# Save model with version tag
model_version = f"v{datetime.now().strftime('%Y.%m.%d')}"
model.save_model(f"models/production_model_{model_version}.h5")

# Keep last 10 versions
models = sorted(glob.glob("models/production_model_v*.h5"))
for old_model in models[:-10]:
    os.remove(old_model)
```

## Monitoring Commands

```bash
# Check service status
sudo systemctl status hvac-training
sudo systemctl status hvac-api

# View logs
sudo journalctl -u hvac-training -f
sudo journalctl -u hvac-api -f

# Monitor resources
htop
nvidia-smi  # For GPU

# Check API health
curl http://localhost:8000/health

# Database connections
psql -U hvac_user -d hvac_sensor_data -c "SELECT COUNT(*) FROM sensor_readings;"
```

---

This deployment guide provides a comprehensive foundation for production deployment. Adjust based on your specific infrastructure and requirements.
