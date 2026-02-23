"""
Configuration file for HVAC Predictive Maintenance System
"""
import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class DatabaseConfig:
    """Database connection configuration"""
    host: str = "localhost"
    port: int = 5432
    database: str = "hvac_sensor_data"
    user: str = "your_username"
    password: str = "your_password"
    table_name: str = "sensor_readings"


@dataclass
class DataPipelineConfig:
    """Data pipeline configuration"""
    # Time series parameters
    sequence_length: int = 24  # Hours of historical data for prediction
    forecast_horizon: int = 1  # Hours to predict ahead
    train_ratio: float = 0.7
    validation_ratio: float = 0.15
    test_ratio: float = 0.15
    
    # Feature engineering
    rolling_windows: list = None
    add_time_features: bool = True
    
    # Scaling
    scaler_type: str = "standard"  # 'standard', 'minmax', 'robust'
    
    # Anomaly detection thresholds
    anomaly_threshold: float = 3.0  # Standard deviations
    
    def __post_init__(self):
        if self.rolling_windows is None:
            self.rolling_windows = [3, 6, 12, 24]


@dataclass
class ModelConfig:
    """LSTM Model configuration"""
    # Architecture
    lstm_units: list = None
    dropout_rate: float = 0.2
    recurrent_dropout: float = 0.2
    dense_units: list = None
    
    # Training
    batch_size: int = 32
    epochs: int = 20
    learning_rate: float = 0.001
    
    # Callbacks
    early_stopping_patience: int = 15
    reduce_lr_patience: int = 5
    reduce_lr_factor: float = 0.5
    
    # Model checkpointing
    checkpoint_dir: str = "models/checkpoints"
    save_best_only: bool = True
    
    def __post_init__(self):
        if self.lstm_units is None:
            self.lstm_units = [128, 64, 32]
        if self.dense_units is None:
            self.dense_units = [64, 32]


@dataclass
class HyperparameterTuningConfig:
    """Hyperparameter tuning configuration"""
    method: str = "optuna"  # 'optuna', 'grid_search', 'random_search'
    n_trials: int = 50
    timeout: int = 3600  # seconds
    
    # Search space
    lstm_units_range: tuple = (32, 256)
    dropout_range: tuple = (0.1, 0.5)
    learning_rate_range: tuple = (1e-4, 1e-2)
    batch_size_choices: list = None
    
    def __post_init__(self):
        if self.batch_size_choices is None:
            self.batch_size_choices = [16, 32, 64, 128]


@dataclass
class ForecastingConfig:
    """Forecasting pipeline configuration"""
    prediction_interval: float = 0.95  # Confidence interval
    anomaly_detection: bool = True
    save_predictions: bool = True
    output_dir: str = "predictions"
    
    # Real-time forecasting
    buffer_size: int = 100
    update_frequency: int = 60  # seconds


@dataclass
class Config:
    """Main configuration class"""
    # Sub-configurations
    database: DatabaseConfig = None
    data_pipeline: DataPipelineConfig = None
    model: ModelConfig = None
    hyperparameter_tuning: HyperparameterTuningConfig = None
    forecasting: ForecastingConfig = None
    
    # General settings
    random_seed: int = 42
    log_level: str = "INFO"
    log_dir: str = "logs"
    model_dir: str = "models"
    data_dir: str = "data"
    results_dir: str = "results"
    
    # Execution mode
    debug_mode: bool = False
    use_gpu: bool = True
    
    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig()
        if self.data_pipeline is None:
            self.data_pipeline = DataPipelineConfig()
        if self.model is None:
            self.model = ModelConfig()
        if self.hyperparameter_tuning is None:
            self.hyperparameter_tuning = HyperparameterTuningConfig()
        if self.forecasting is None:
            self.forecasting = ForecastingConfig()
        
        # Create directories
        self._create_directories()
    
    def _create_directories(self):
        """Create necessary directories"""
        dirs = [
            self.log_dir,
            self.model_dir,
            self.data_dir,
            self.results_dir,
            self.model.checkpoint_dir,
            self.forecasting.output_dir
        ]
        for dir_path in dirs:
            os.makedirs(dir_path, exist_ok=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'database': self.database.__dict__,
            'data_pipeline': self.data_pipeline.__dict__,
            'model': self.model.__dict__,
            'hyperparameter_tuning': self.hyperparameter_tuning.__dict__,
            'forecasting': self.forecasting.__dict__,
            'random_seed': self.random_seed,
            'log_level': self.log_level,
            'debug_mode': self.debug_mode,
            'use_gpu': self.use_gpu
        }


# Default configuration instance
default_config = Config()
