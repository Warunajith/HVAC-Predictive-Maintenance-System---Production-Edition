"""
Utility functions for HVAC Predictive Maintenance System
"""
import logging
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Tuple, Dict, Any, Optional
from datetime import datetime
import json
import os
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import tensorflow as tf


def setup_logging(log_dir: str = "logs", log_level: str = "INFO") -> logging.Logger:
    """
    Setup logging configuration
    
    Args:
        log_dir: Directory to save log files
        log_level: Logging level
        
    Returns:
        Configured logger
    """
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"hvac_maintenance_{timestamp}.log")
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    # Configure logger
    logger = logging.getLogger("HVAC_Maintenance")
    logger.setLevel(getattr(logging, log_level.upper()))
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    logger.info(f"Logging initialized. Log file: {log_file}")
    
    return logger


def set_random_seeds(seed: int = 42):
    """Set random seeds for reproducibility"""
    np.random.seed(seed)
    tf.random.set_seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    os.environ['TF_DETERMINISTIC_OPS'] = '1'


def configure_gpu(use_gpu: bool = True, memory_growth: bool = True):
    """
    Configure GPU settings
    
    Args:
        use_gpu: Whether to use GPU
        memory_growth: Enable memory growth to avoid allocating all GPU memory
    """
    if use_gpu:
        gpus = tf.config.list_physical_devices('GPU')
        if gpus:
            try:
                if memory_growth:
                    for gpu in gpus:
                        tf.config.experimental.set_memory_growth(gpu, True)
                logging.info(f"GPU configured: {len(gpus)} GPU(s) available")
            except RuntimeError as e:
                logging.error(f"GPU configuration error: {e}")
        else:
            logging.warning("No GPU found. Using CPU.")
    else:
        os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
        logging.info("GPU disabled. Using CPU only.")


def calculate_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """
    Calculate regression metrics
    
    Args:
        y_true: True values
        y_pred: Predicted values
        
    Returns:
        Dictionary of metrics
    """
    mse = mean_squared_error(y_true, y_pred)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    
    # MAPE (Mean Absolute Percentage Error)
    mask = y_true != 0
    mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100 if mask.sum() > 0 else 0
    
    # SMAPE (Symmetric Mean Absolute Percentage Error)
    smape = np.mean(2.0 * np.abs(y_pred - y_true) / (np.abs(y_true) + np.abs(y_pred))) * 100
    
    return {
        'MSE': float(mse),
        'RMSE': float(rmse),
        'MAE': float(mae),
        'R2': float(r2),
        'MAPE': float(mape),
        'SMAPE': float(smape)
    }


def plot_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    timestamps: Optional[np.ndarray] = None,
    title: str = "Predictions vs Actual",
    save_path: Optional[str] = None
):
    """
    Plot predictions against actual values
    
    Args:
        y_true: True values
        y_pred: Predicted values
        timestamps: Optional timestamps
        title: Plot title
        save_path: Path to save the plot
    """
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    
    # Plot 1: Time series comparison
    ax1 = axes[0, 0]
    if timestamps is not None:
        ax1.plot(timestamps, y_true, label='Actual', alpha=0.7, linewidth=2)
        ax1.plot(timestamps, y_pred, label='Predicted', alpha=0.7, linewidth=2)
    else:
        ax1.plot(y_true, label='Actual', alpha=0.7, linewidth=2)
        ax1.plot(y_pred, label='Predicted', alpha=0.7, linewidth=2)
    ax1.set_title('Predictions vs Actual Values')
    ax1.set_xlabel('Time' if timestamps is not None else 'Sample')
    ax1.set_ylabel('Value')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Scatter plot
    ax2 = axes[0, 1]
    ax2.scatter(y_true, y_pred, alpha=0.5)
    min_val = min(y_true.min(), y_pred.min())
    max_val = max(y_true.max(), y_pred.max())
    ax2.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Prediction')
    ax2.set_xlabel('Actual Values')
    ax2.set_ylabel('Predicted Values')
    ax2.set_title('Scatter Plot')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Residuals
    ax3 = axes[1, 0]
    residuals = y_true - y_pred
    if timestamps is not None:
        ax3.scatter(timestamps, residuals, alpha=0.5)
    else:
        ax3.scatter(range(len(residuals)), residuals, alpha=0.5)
    ax3.axhline(y=0, color='r', linestyle='--', linewidth=2)
    ax3.set_xlabel('Time' if timestamps is not None else 'Sample')
    ax3.set_ylabel('Residuals')
    ax3.set_title('Residual Plot')
    ax3.grid(True, alpha=0.3)
    
    # Plot 4: Residuals distribution
    ax4 = axes[1, 1]
    ax4.hist(residuals, bins=50, alpha=0.7, edgecolor='black')
    ax4.set_xlabel('Residuals')
    ax4.set_ylabel('Frequency')
    ax4.set_title('Residual Distribution')
    ax4.axvline(x=0, color='r', linestyle='--', linewidth=2)
    ax4.grid(True, alpha=0.3)
    
    plt.suptitle(title, fontsize=16, y=1.00)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        logging.info(f"Plot saved to {save_path}")
    
    plt.close()


def plot_training_history(
    history: tf.keras.callbacks.History,
    save_path: Optional[str] = None
):
    """
    Plot training history
    
    Args:
        history: Keras training history
        save_path: Path to save the plot
    """
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    
    # Plot loss
    ax1 = axes[0]
    ax1.plot(history.history['loss'], label='Training Loss', linewidth=2)
    if 'val_loss' in history.history:
        ax1.plot(history.history['val_loss'], label='Validation Loss', linewidth=2)
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.set_title('Model Loss')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot metrics (if available)
    ax2 = axes[1]
    metric_keys = [key for key in history.history.keys() 
                   if key not in ['loss', 'val_loss'] and not key.startswith('val_')]
    
    if metric_keys:
        for key in metric_keys:
            ax2.plot(history.history[key], label=f'Training {key}', linewidth=2)
            val_key = f'val_{key}'
            if val_key in history.history:
                ax2.plot(history.history[val_key], label=f'Validation {key}', linewidth=2)
        ax2.set_xlabel('Epoch')
        ax2.set_ylabel('Metric Value')
        ax2.set_title('Model Metrics')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
    else:
        ax2.text(0.5, 0.5, 'No additional metrics to display', 
                ha='center', va='center', fontsize=12)
        ax2.axis('off')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        logging.info(f"Training history plot saved to {save_path}")
    
    plt.close()


def save_metrics(metrics: Dict[str, float], filepath: str):
    """
    Save metrics to JSON file
    
    Args:
        metrics: Dictionary of metrics
        filepath: Path to save metrics
    """
    with open(filepath, 'w') as f:
        json.dump(metrics, f, indent=4)
    logging.info(f"Metrics saved to {filepath}")


def load_metrics(filepath: str) -> Dict[str, float]:
    """
    Load metrics from JSON file
    
    Args:
        filepath: Path to metrics file
        
    Returns:
        Dictionary of metrics
    """
    with open(filepath, 'r') as f:
        metrics = json.load(f)
    return metrics


def detect_anomalies(
    values: np.ndarray,
    threshold: float = 3.0,
    method: str = 'zscore'
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Detect anomalies in time series data
    
    Args:
        values: Time series values
        threshold: Anomaly threshold
        method: Detection method ('zscore', 'iqr')
        
    Returns:
        Tuple of (anomaly_mask, anomaly_scores)
    """
    if method == 'zscore':
        mean = np.mean(values)
        std = np.std(values)
        z_scores = np.abs((values - mean) / std)
        anomaly_mask = z_scores > threshold
        anomaly_scores = z_scores
        
    elif method == 'iqr':
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1
        lower_bound = q1 - threshold * iqr
        upper_bound = q3 + threshold * iqr
        anomaly_mask = (values < lower_bound) | (values > upper_bound)
        # Normalize scores
        anomaly_scores = np.abs(values - np.median(values)) / iqr
        
    else:
        raise ValueError(f"Unknown method: {method}")
    
    return anomaly_mask, anomaly_scores


def create_prediction_intervals(
    predictions: np.ndarray,
    residuals: np.ndarray,
    confidence: float = 0.95
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create prediction intervals
    
    Args:
        predictions: Model predictions
        residuals: Historical residuals
        confidence: Confidence level
        
    Returns:
        Tuple of (lower_bound, upper_bound)
    """
    from scipy import stats
    
    # Calculate standard error
    std_error = np.std(residuals)
    
    # Calculate critical value
    alpha = 1 - confidence
    critical_value = stats.norm.ppf(1 - alpha/2)
    
    # Calculate intervals
    margin = critical_value * std_error
    lower_bound = predictions - margin
    upper_bound = predictions + margin
    
    return lower_bound, upper_bound


def format_timestamp(timestamp: pd.Timestamp) -> str:
    """Format timestamp for display"""
    return timestamp.strftime("%Y-%m-%d %H:%M:%S")


def validate_data(df: pd.DataFrame, required_columns: list) -> bool:
    """
    Validate dataframe structure
    
    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        
    Returns:
        True if valid, raises ValueError otherwise
    """
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    if df.empty:
        raise ValueError("DataFrame is empty")
    
    return True


def print_model_summary(metrics: Dict[str, float], logger: Optional[logging.Logger] = None):
    """
    Print formatted model performance summary
    
    Args:
        metrics: Dictionary of metrics
        logger: Optional logger
    """
    summary = "\n" + "="*50 + "\n"
    summary += "MODEL PERFORMANCE SUMMARY\n"
    summary += "="*50 + "\n"
    
    for metric, value in metrics.items():
        summary += f"{metric:15s}: {value:12.6f}\n"
    
    summary += "="*50 + "\n"
    
    if logger:
        logger.info(summary)
    else:
        print(summary)
