# Quick Start Guide

Get started with the HVAC Predictive Maintenance System in 5 minutes!

## 🚀 Quick Setup (5 Minutes)

### Step 1: Install Dependencies (2 minutes)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Linux/Mac
# OR
venv\Scripts\activate  # On Windows

# Install packages
pip install -r requirements.txt
```

### Step 2: Create Sample Data (30 seconds)

```bash
python main.py --create-sample-data
```

This creates `data/sample_hvac_data.csv` with 10,000 synthetic HVAC sensor readings.

### Step 3: Run Complete Pipeline (2-3 minutes)

```bash
python main.py --mode complete --data-source csv --data-path data/sample_hvac_data.csv
```

**What happens:**
1. ✅ Loads and preprocesses data
2. ✅ Engineers 35+ features
3. ✅ Trains LSTM model
4. ✅ Evaluates performance
5. ✅ Makes predictions
6. ✅ Detects anomalies
7. ✅ Generates maintenance alerts

### Step 4: View Results

After completion, check these directories:

**Models:**
```
models/
├── final_model_TIMESTAMP.h5    # Trained model
├── scaler.pkl                   # Data scaler
└── feature_columns.txt          # Feature names
```

**Results:**
```
results/
├── training_history_TIMESTAMP.png      # Training curves
├── test_predictions_TIMESTAMP.png      # Prediction plots
├── test_metrics_TIMESTAMP.json         # Performance metrics
└── optuna_study_TIMESTAMP.json         # Hyperparameter tuning results
```

**Predictions:**
```
predictions/
├── predictions_TIMESTAMP.csv               # All predictions
└── maintenance_alerts_TIMESTAMP.json      # Maintenance alerts
```

## 📊 Understanding the Output

### Performance Metrics

Open `results/test_metrics_TIMESTAMP.json`:

```json
{
    "RMSE": 0.5234,      // Lower is better
    "MAE": 0.4123,       // Lower is better
    "R2": 0.9456,        // Higher is better (max 1.0)
    "MAPE": 1.87,        // Lower is better (percentage)
    "SMAPE": 1.92        // Lower is better (percentage)
}
```

**Good Performance:**
- RMSE < 1.0
- MAE < 0.8
- R² > 0.85
- MAPE < 5%

### Predictions File

`predictions/predictions_TIMESTAMP.csv` contains:

| timestamp | prediction | lower_bound | upper_bound | is_anomaly | anomaly_score |
|-----------|-----------|-------------|-------------|------------|---------------|
| 2024-01-15 10:00 | 22.45 | 21.89 | 23.01 | False | 0.32 |
| 2024-01-15 11:00 | 26.78 | 26.22 | 27.34 | True | 3.45 |

### Maintenance Alerts

`predictions/maintenance_alerts_TIMESTAMP.json`:

```json
[
    {
        "timestamp": "2024-01-15 11:00:00",
        "type": "ANOMALY",
        "severity": "HIGH",
        "predicted_value": 26.78,
        "message": "Anomaly detected in prediction pattern"
    }
]
```

## 🎯 Next Steps

### 1. Run with Your Own Data

```bash
# Prepare your CSV file with columns: TransactionTime, Value
python main.py --mode complete --data-source csv --data-path your_data.csv
```

### 2. Use SQL Database

Update `config.py` with your database credentials, then:

```bash
python main.py --mode complete --data-source sql
```

### 3. Enable Hyperparameter Tuning

```bash
python main.py --mode complete \
    --data-source csv \
    --data-path data/sample_hvac_data.csv \
    --tune-hyperparameters
```

**Note:** This takes longer (30-60 minutes) but finds optimal model parameters.

### 4. Try Bidirectional LSTM

```bash
python main.py --mode complete \
    --data-source csv \
    --data-path data/sample_hvac_data.csv \
    --use-bidirectional
```

### 5. Run Interactive Examples

```bash
python example_usage.py
```

Choose from 7 interactive examples showing different features.

## 🔧 Customization

### Adjust Model Size

Edit `config.py`:

```python
@dataclass
class ModelConfig:
    lstm_units: list = [256, 128, 64]  # Larger model
    dense_units: list = [128, 64]
    batch_size: int = 64
    epochs: int = 100
```

### Change Prediction Horizon

```python
@dataclass
class DataPipelineConfig:
    sequence_length: int = 48  # Use 48 hours of history
    forecast_horizon: int = 6  # Predict 6 hours ahead
```

### Adjust Anomaly Sensitivity

```python
@dataclass
class DataPipelineConfig:
    anomaly_threshold: float = 2.5  # Lower = more sensitive
```

## 📈 Monitoring Training

### View TensorBoard

While training is running:

```bash
tensorboard --logdir logs/tensorboard
```

Open browser to `http://localhost:6006`

### Check Logs

```bash
tail -f logs/hvac_maintenance_*.log
```

## 🐛 Common Issues

### Issue: Out of Memory

**Solution 1:** Reduce batch size
```python
config.model.batch_size = 16  # Instead of 32
```

**Solution 2:** Reduce sequence length
```python
config.data_pipeline.sequence_length = 12  # Instead of 24
```

### Issue: Training Too Slow

**Solution 1:** Reduce epochs
```python
config.model.epochs = 50  # Instead of 100
```

**Solution 2:** Disable hyperparameter tuning
```bash
python main.py --mode training  # Without --tune-hyperparameters
```

### Issue: Poor Predictions

**Solutions:**
1. Increase sequence length (more context)
2. Add more training data
3. Enable hyperparameter tuning
4. Check data quality (missing values, outliers)

## 💡 Pro Tips

1. **Start Small**: Begin with 1-2 months of data for initial testing
2. **Monitor GPU**: Use `nvidia-smi` to check GPU utilization
3. **Save Checkpoints**: Best model is automatically saved during training
4. **Version Models**: Models are timestamped automatically
5. **Regular Retraining**: Retrain monthly with new data for best performance

## 📚 Learn More

- **Full Documentation**: See `README.md`
- **Deployment Guide**: See `DEPLOYMENT.md`
- **Code Examples**: See `example_usage.py`
- **API Reference**: See docstrings in Python files

## ✅ Success Checklist

After running the quick start, you should have:

- [x] Sample data generated
- [x] Model trained and saved
- [x] Predictions generated
- [x] Anomalies detected
- [x] Maintenance alerts created
- [x] Visualizations saved
- [x] Metrics calculated

**Congratulations! You're ready to use the HVAC Predictive Maintenance System! 🎉**

## 🆘 Need Help?

1. Check the logs in `logs/` directory
2. Review error messages carefully
3. Ensure all dependencies are installed
4. Verify Python version is 3.10+
5. Check GPU availability (optional but recommended)

## 🚀 Ready for Production?

See `DEPLOYMENT.md` for:
- Database setup
- API deployment
- Monitoring and alerting
- Scaling strategies
- Security best practices
