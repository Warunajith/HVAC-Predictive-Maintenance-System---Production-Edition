# Docker Setup Guide - HVAC Predictive Maintenance System

Complete guide for deploying the HVAC Predictive Maintenance System using Docker.

## 📋 Prerequisites

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher
- **System Requirements**:
  - CPU: 4+ cores recommended
  - RAM: 8GB minimum, 16GB recommended
  - Storage: 20GB free space

### Install Docker (if not already installed)

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

**macOS:**
```bash
brew install --cask docker
```

**Windows:**
Download and install [Docker Desktop](https://www.docker.com/products/docker-desktop)

### Verify Installation
```bash
docker --version
docker-compose --version
```

## 🚀 Quick Start (5 Minutes)

### 1. Clone or Copy Project Files

Ensure you have this directory structure:
```
hvac-predictive-maintenance/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   └── database.py
├── frontend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app.py
├── config.py
├── data_pipeline.py
├── model.py
├── training_pipeline.py
├── forecasting_pipeline.py
├── utils.py
├── docker-compose.yml
├── init-db.sql
└── .env.example
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your settings
nano .env  # or use your preferred editor
```

**Important**: Generate a secure SECRET_KEY:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Add this to your `.env` file.

### 3. Build and Start Services

```bash
# Build images (first time only)
docker-compose build

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend (Streamlit)**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Database**: localhost:5432

## 📦 Service Details

### PostgreSQL Database
- **Container**: `hvac_postgres`
- **Port**: 5432
- **Database**: `hvac_maintenance`
- **User**: `postgres`
- **Password**: `postgres` (change in production!)

### FastAPI Backend
- **Container**: `hvac_backend`
- **Port**: 8000
- **Features**:
  - User authentication (JWT)
  - File upload handling
  - Pipeline orchestration
  - RESTful API endpoints

### Streamlit Frontend
- **Container**: `hvac_frontend`
- **Port**: 8501
- **Features**:
  - User login/registration
  - File upload interface
  - Real-time pipeline monitoring
  - Interactive result visualizations

## 🎯 Using the System

### Step 1: Register/Login

1. Open http://localhost:8501 in your browser
2. Click "Register" tab
3. Create a new account
4. Login with your credentials

### Step 2: Upload Data

1. Navigate to "Upload Data" page
2. Prepare your CSV file with columns:
   - `TransactionTime`: Timestamp (YYYY-MM-DD HH:MM:SS)
   - `Value`: Sensor reading (float)
3. Upload the file
4. Click "Upload and Start Pipeline"

### Step 3: Monitor Progress

1. System automatically navigates to monitoring page
2. Watch real-time progress:
   - Data Preprocessing
   - Model Training
   - Forecasting
3. Auto-refreshes every 5 seconds

### Step 4: View Results

1. Once complete, click "View Results"
2. Explore:
   - Model performance metrics
   - Time series chart with 100-step forecast
   - Detected anomalies
   - Maintenance alerts
3. Download predictions as CSV

## 🛠️ Docker Commands Reference

### Starting Services

```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d backend

# Start with logs visible
docker-compose up
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes data!)
docker-compose down -v
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres

# Last 100 lines
docker-compose logs --tail=100 backend
```

### Rebuilding Services

```bash
# Rebuild all
docker-compose build

# Rebuild specific service
docker-compose build backend

# Rebuild and restart
docker-compose up -d --build
```

### Accessing Containers

```bash
# Backend shell
docker-compose exec backend bash

# Frontend shell
docker-compose exec frontend bash

# Database shell
docker-compose exec postgres psql -U postgres -d hvac_maintenance
```

### Health Checks

```bash
# Check container status
docker-compose ps

# Check backend health
curl http://localhost:8000/health

# Check frontend health
curl http://localhost:8501/_stcore/health
```

## 🗄️ Database Management

### Connect to Database

```bash
# Using docker-compose
docker-compose exec postgres psql -U postgres -d hvac_maintenance

# Using psql (if installed locally)
psql -h localhost -p 5432 -U postgres -d hvac_maintenance
```

### Common SQL Queries

```sql
-- List all users
SELECT id, username, email, is_active FROM users;

-- View recent pipeline executions
SELECT id, user_id, status, current_stage, progress_percentage, started_at 
FROM pipeline_executions 
ORDER BY started_at DESC LIMIT 10;

-- Count predictions
SELECT COUNT(*) FROM predictions;

-- View anomalies
SELECT timestamp, value, anomaly_score, anomaly_type 
FROM anomalies 
ORDER BY anomaly_score DESC LIMIT 20;
```

### Backup Database

```bash
# Create backup
docker-compose exec postgres pg_dump -U postgres hvac_maintenance > backup.sql

# Restore backup
docker-compose exec -T postgres psql -U postgres hvac_maintenance < backup.sql
```

## 🔧 Troubleshooting

### Services Won't Start

```bash
# Check if ports are in use
sudo lsof -i :8000  # Backend
sudo lsof -i :8501  # Frontend
sudo lsof -i :5432  # Database

# View detailed logs
docker-compose logs

# Restart services
docker-compose restart
```

### Database Connection Issues

```bash
# Check database container
docker-compose ps postgres

# Test database connection
docker-compose exec postgres pg_isready -U postgres

# Check database logs
docker-compose logs postgres
```

### Frontend Can't Reach Backend

```bash
# Verify network
docker network ls
docker network inspect hvac-predictive-maintenance_hvac_network

# Check backend health
curl http://localhost:8000/health

# Restart frontend
docker-compose restart frontend
```

### Out of Memory

```bash
# Check resource usage
docker stats

# Increase Docker memory limit (Docker Desktop)
# Settings -> Resources -> Memory: 8GB+

# Reduce model complexity in config.py
```

### Reset Everything

```bash
# WARNING: This deletes all data!
docker-compose down -v
docker system prune -a
docker-compose up -d --build
```

## 📊 Monitoring and Logs

### View Resource Usage

```bash
# Real-time stats
docker stats

# Disk usage
docker system df
```

### Persistent Logs

Logs are stored in Docker volumes:
```bash
# Backend logs
docker-compose exec backend ls -la /app/logs

# Copy logs to host
docker cp hvac_backend:/app/logs ./backend_logs
```

## 🔒 Security Considerations

### Production Deployment

1. **Change Default Passwords**:
   ```bash
   # Generate secure password
   openssl rand -base64 32
   ```
   Update in `.env`:
   ```
   DB_PASSWORD=<generated-password>
   SECRET_KEY=<generated-secret>
   ```

2. **Use HTTPS**:
   - Add Nginx reverse proxy
   - Use Let's Encrypt for SSL certificates

3. **Restrict Network Access**:
   ```yaml
   # In docker-compose.yml, remove port exposure for backend
   # Access backend only through frontend
   ```

4. **Environment Variables**:
   - Never commit `.env` to version control
   - Use Docker secrets for production

5. **Regular Updates**:
   ```bash
   docker-compose pull
   docker-compose up -d
   ```

## 🚢 Production Deployment

### Using Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml hvac

# Scale services
docker service scale hvac_backend=3
docker service scale hvac_frontend=2
```

### Using Kubernetes

```bash
# Convert to Kubernetes
kompose convert -f docker-compose.yml

# Deploy to cluster
kubectl apply -f .
```

### Cloud Deployment

#### AWS ECS/Fargate
1. Push images to ECR
2. Create task definitions
3. Configure load balancer
4. Deploy services

#### Google Cloud Run
1. Push images to GCR
2. Deploy as Cloud Run services
3. Configure Cloud SQL for PostgreSQL

#### Azure Container Instances
1. Push to ACR
2. Create container groups
3. Configure Azure Database for PostgreSQL

## 📈 Performance Optimization

### Database

```sql
-- Create indices for faster queries
CREATE INDEX idx_predictions_timestamp ON predictions(timestamp);
CREATE INDEX idx_predictions_pipeline ON predictions(pipeline_id);
CREATE INDEX idx_anomalies_timestamp ON anomalies(timestamp);
```

### Backend

```yaml
# In docker-compose.yml, add resource limits
backend:
  deploy:
    resources:
      limits:
        cpus: '2'
        memory: 4G
      reservations:
        cpus: '1'
        memory: 2G
```

### Caching

Add Redis for caching:
```yaml
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

## 🧪 Development Mode

### Hot Reload

Both frontend and backend support hot reload:
```bash
# Start in development mode
docker-compose up

# Code changes automatically trigger reload
```

### Debug Mode

```bash
# Enable debug logging
# In .env:
DEBUG=true
LOG_LEVEL=DEBUG

# Restart services
docker-compose restart
```

## 📝 Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | postgres | Database host |
| `DB_PORT` | 5432 | Database port |
| `DB_NAME` | hvac_maintenance | Database name |
| `DB_USER` | postgres | Database user |
| `DB_PASSWORD` | postgres | Database password |
| `SECRET_KEY` | - | JWT secret key |
| `API_BASE_URL` | http://backend:8000 | Backend API URL |
| `USE_GPU` | false | Enable GPU for training |

## 🆘 Getting Help

### Check Application Health

```bash
# Health check script
#!/bin/bash
echo "Checking services..."
curl -f http://localhost:8000/health && echo "✓ Backend OK" || echo "✗ Backend Failed"
curl -f http://localhost:8501/_stcore/health && echo "✓ Frontend OK" || echo "✗ Frontend Failed"
docker-compose exec postgres pg_isready -U postgres && echo "✓ Database OK" || echo "✗ Database Failed"
```

### Common Issues and Solutions

**Issue**: "Port already in use"
```bash
# Find and kill process using port
sudo lsof -ti:8000 | xargs kill -9
```

**Issue**: "No space left on device"
```bash
# Clean up Docker
docker system prune -a --volumes
```

**Issue**: "Permission denied"
```bash
# Fix permissions
sudo chown -R $USER:$USER .
```

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Reference](https://docs.docker.com/compose/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

---

**System Status**: http://localhost:8000/health
**Documentation**: http://localhost:8000/docs
**Frontend**: http://localhost:8501

**Happy Predicting! 🚀**
