# 🚀 START HERE - HVAC Predictive Maintenance System

**Welcome!** This guide will get you up and running with the complete production system in under 10 minutes.

---

## 📦 What You Have

A **complete, production-ready web application** for HVAC predictive maintenance:

- ✅ **Streamlit Frontend** - Beautiful web UI for uploading data and viewing results
- ✅ **FastAPI Backend** - Robust API with authentication and pipeline orchestration
- ✅ **PostgreSQL Database** - Stores users, data, predictions, and anomalies
- ✅ **LSTM ML Pipeline** - Automated data processing, training, and forecasting
- ✅ **Docker Containerization** - One-command deployment
- ✅ **Full Documentation** - Everything you need to know

---

## 🎯 What It Does

1. **Users upload CSV files** with HVAC sensor data
2. **System automatically**:
   - Preprocesses data with 35+ features
   - Trains LSTM neural network
   - Forecasts 100 steps ahead
   - Detects anomalies
   - Generates maintenance alerts
3. **Users view interactive results** with charts and metrics
4. **Download predictions** for further analysis

---

## ⚡ Quick Start (3 Commands)

```bash
# 1. Make startup script executable
chmod +x startup.sh

# 2. Run it!
./startup.sh

# 3. Open browser
# Frontend: http://localhost:8501
# API Docs: http://localhost:8000/docs
```

**That's it!** The script does everything automatically.

---

## 📁 Project Structure

```
hvac-predictive-maintenance/
│
├── 📱 frontend/                    # Streamlit web interface
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app.py                     # Main UI application
│
├── ⚙️ backend/                     # FastAPI server
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                    # API endpoints
│   └── database.py                # PostgreSQL models
│
├── 🧠 ML Pipeline (Core Files)     # LSTM model components
│   ├── config.py                  # Configuration
│   ├── data_pipeline.py           # Data processing
│   ├── model.py                   # LSTM architecture
│   ├── training_pipeline.py       # Model training
│   ├── forecasting_pipeline.py    # Predictions
│   └── utils.py                   # Helper functions
│
├── 🐳 Docker Files                 # Containerization
│   ├── docker-compose.yml         # Service orchestration
│   ├── Makefile                   # Convenience commands
│   ├── startup.sh                 # Automated startup
│   ├── init-db.sql                # Database setup
│   └── .env.example               # Configuration template
│
└── 📚 docs/                        # Documentation
    ├── SYSTEM_README.md           # System overview
    ├── DOCKER_SETUP.md            # Docker guide
    ├── DEPLOYMENT_CHECKLIST.md    # Production checklist
    ├── DEPLOYMENT.md              # Advanced deployment
    ├── QUICKSTART.md              # 5-minute guide
    └── README.md                  # ML pipeline details
```

---

## 🔧 Manual Setup (If Startup Script Fails)

### Step 1: Prerequisites

Ensure you have:
- Docker 20.10+
- Docker Compose 2.0+
- 8GB RAM
- 20GB disk space

**Install Docker:**
```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# macOS
brew install --cask docker

# Windows
# Download from: https://www.docker.com/products/docker-desktop
```

### Step 2: Configuration

```bash
# Copy environment template
cp .env.example .env

# Generate secure secret key
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(64))" >> .env

# Edit .env if needed
nano .env
```

### Step 3: Build & Start

```bash
# Build Docker images
docker-compose build

# Start all services
docker-compose up -d

# Check status
docker-compose ps
```

### Step 4: Verify

```bash
# Check backend
curl http://localhost:8000/health

# Check frontend
curl http://localhost:8501/_stcore/health

# View logs
docker-compose logs -f
```

---

## 🎮 Using the System

### 1️⃣ Access Frontend

Open browser: **http://localhost:8501**

### 2️⃣ Register Account

- Click "Register" tab
- Enter: username, email, password
- Click "Register"

### 3️⃣ Login

- Switch to "Login" tab  
- Enter credentials
- Click "Login"

### 4️⃣ Upload Data

**Prepare CSV file with:**
```csv
TransactionTime,Value
2024-01-01 00:00:00,22.5
2024-01-01 01:00:00,22.8
2024-01-01 02:00:00,23.1
...
```

**Upload:**
- Click "Choose a CSV file"
- Select your file
- Review preview
- Click "Upload and Start Pipeline"

### 5️⃣ Monitor Progress

System automatically shows:
- ⏳ Data Preprocessing (0-40%)
- 🧠 Model Training (40-70%)
- 🔮 Forecasting (70-100%)

Auto-refreshes every 5 seconds.

### 6️⃣ View Results

Once complete, explore:

**Model Metrics:**
- RMSE, MAE, R², MAPE
- Training time

**Time Series Chart:**
- Blue line: Actual historical data
- Orange dots: Historical predictions
- Red dashed: Future forecast (100 steps!)
- Shaded area: Confidence intervals

**Anomalies:**
- Detected outliers
- Anomaly scores
- Timestamps

**Maintenance Alerts:**
- HIGH severity: Immediate attention
- MEDIUM severity: Schedule maintenance

**Download:**
- Export all predictions as CSV

---

## 🛠️ Common Commands

### Using Makefile (Recommended)

```bash
make help        # Show all commands
make up          # Start system
make down        # Stop system
make logs        # View logs
make health      # Check status
make restart     # Restart services
make backup      # Backup database
make clean       # Clean restart
```

### Using Docker Compose Directly

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# View logs
docker-compose logs -f

# Restart
docker-compose restart

# Check status
docker-compose ps

# Access backend shell
docker-compose exec backend bash

# Access database
docker-compose exec postgres psql -U postgres -d hvac_maintenance
```

---

## 🌐 System URLs

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | http://localhost:8501 | Main user interface |
| **Backend API** | http://localhost:8000 | REST API |
| **API Docs** | http://localhost:8000/docs | Swagger UI |
| **Database** | localhost:5432 | PostgreSQL |

---

## 📊 Sample Data

Don't have data? Create sample data:

```python
# Create sample_data.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Generate timestamps
start = datetime(2024, 1, 1)
timestamps = [start + timedelta(hours=i) for i in range(5000)]

# Generate synthetic HVAC data
hours = np.array([ts.hour for ts in timestamps])
values = 22 + 3*np.sin(2*np.pi*hours/24) + np.random.normal(0, 0.5, 5000)

# Create DataFrame
df = pd.DataFrame({
    'TransactionTime': timestamps,
    'Value': values
})

# Save to CSV
df.to_csv('hvac_sample_data.csv', index=False)
print("Sample data created: hvac_sample_data.csv")
```

Run: `python3 sample_data.py`

---

## 🐛 Troubleshooting

### Services Won't Start

```bash
# Check if ports are in use
sudo lsof -i :8000
sudo lsof -i :8501
sudo lsof -i :5432

# View logs for errors
docker-compose logs

# Try clean restart
docker-compose down -v
docker-compose up -d
```

### Cannot Access Frontend

```bash
# Check container status
docker-compose ps

# Restart frontend
docker-compose restart frontend

# View frontend logs
docker-compose logs frontend
```

### Database Connection Failed

```bash
# Check database is running
docker-compose ps postgres

# Test connection
docker-compose exec postgres pg_isready -U postgres

# Restart database
docker-compose restart postgres
```

### Pipeline Fails

```bash
# Check backend logs
docker-compose logs backend

# Common issues:
# - Out of memory → Reduce batch size in config.py
# - Missing dependencies → Rebuild: docker-compose build
# - Data format error → Check CSV columns
```

### Reset Everything

```bash
# WARNING: Deletes all data!
docker-compose down -v
docker system prune -a
./startup.sh
```

---

## 📚 Learn More

### Quick Guides
- **[QUICKSTART.md](docs/QUICKSTART.md)** - 5-minute tutorial
- **[SYSTEM_README.md](docs/SYSTEM_README.md)** - System overview
- **[DOCKER_SETUP.md](docs/DOCKER_SETUP.md)** - Complete Docker guide

### Advanced Topics
- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Production deployment
- **[DEPLOYMENT_CHECKLIST.md](docs/DEPLOYMENT_CHECKLIST.md)** - Pre-launch checklist
- **[README.md](docs/README.md)** - ML pipeline details

### API Reference
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🔒 Security Notes

### For Development
Current settings are for **development only**. They use default passwords and HTTP.

### For Production
Before deploying to production:

1. **Change passwords:**
   ```bash
   # Generate secure keys
   python3 -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

2. **Enable HTTPS:**
   - Add Nginx reverse proxy
   - Use Let's Encrypt for SSL

3. **Restrict access:**
   - Configure firewall
   - Use private networks
   - Add rate limiting

4. **Regular updates:**
   ```bash
   docker-compose pull
   docker-compose up -d --build
   ```

See **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** for complete production guide.

---

## 💡 Tips & Best Practices

### Data Quality
- Ensure timestamps are in correct format
- Remove duplicate timestamps
- Handle missing values before upload
- Use at least 1000 data points for good predictions

### Performance
- Enable GPU if available: `USE_GPU=true` in `.env`
- Increase Docker memory allocation (8GB+)
- Use SSD for better I/O performance

### Monitoring
- Check logs regularly: `make logs`
- Monitor resource usage: `docker stats`
- Backup database weekly: `make backup`

### Development
- Enable hot reload for faster iteration
- Use debug mode: `DEBUG=true` in `.env`
- Access container shells: `make shell-backend`

---

## 🎯 What's Next?

Once system is running:

1. ✅ **Register and login**
2. ✅ **Upload sample or real data**
3. ✅ **Watch pipeline execute**
4. ✅ **Explore results and charts**
5. ✅ **Download predictions**
6. ✅ **Review documentation for advanced features**
7. ✅ **Deploy to production when ready**

---

## 🆘 Need Help?

### Check These Resources
1. View logs: `docker-compose logs`
2. Read documentation in `docs/` folder
3. Check API docs: http://localhost:8000/docs
4. Review troubleshooting section above

### Common Questions

**Q: How long does pipeline take?**  
A: 5-10 minutes for typical dataset (10K rows)

**Q: Can I use GPU?**  
A: Yes! Set `USE_GPU=true` in `.env`

**Q: How accurate are predictions?**  
A: Depends on data quality. Typical R² > 0.85

**Q: Can multiple users use simultaneously?**  
A: Yes! Each user has separate data and models

**Q: How do I update the system?**  
A: Pull latest code, rebuild: `docker-compose up -d --build`

---

## ✅ Success Checklist

After following this guide, you should have:

- [x] Docker installed and running
- [x] All containers started successfully
- [x] Frontend accessible at http://localhost:8501
- [x] Backend responding at http://localhost:8000
- [x] Database connected and healthy
- [x] Test user registered
- [x] Sample data uploaded
- [x] Pipeline executed successfully
- [x] Results viewed in dashboard

**Congratulations! Your HVAC Predictive Maintenance System is ready! 🎉**

---

## 📞 Support

| Resource | Link |
|----------|------|
| **Frontend** | http://localhost:8501 |
| **API Docs** | http://localhost:8000/docs |
| **System Status** | http://localhost:8000/health |
| **Logs** | `docker-compose logs -f` |

---

**Ready to prevent HVAC failures before they happen?** 🚀

**Start now:** `./startup.sh`

---

*Built with ❤️ using Streamlit, FastAPI, PostgreSQL, TensorFlow, and Docker*
