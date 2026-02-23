"""
Data Pipeline for HVAC Predictive Maintenance System
Handles data loading, preprocessing, feature engineering, and sequence creation
"""
import numpy as np
import pandas as pd
import logging
from typing import Tuple, Optional, Dict, Any
from datetime import datetime, timedelta
import pickle
import os

import psycopg2
from sqlalchemy import create_engine
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.model_selection import train_test_split

from config import Config
from utils import validate_data, detect_anomalies


class DataPipeline:
    """
    Data pipeline for HVAC sensor data processing
    """
    
    def __init__(self, config: Config):
        """
        Initialize data pipeline
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = logging.getLogger("HVAC_Maintenance.DataPipeline")
        self.scaler = None
        self.feature_columns = []
        
        # Initialize scaler based on config
        self._initialize_scaler()
    
    def _initialize_scaler(self):
        """Initialize the appropriate scaler"""
        scaler_type = self.config.data_pipeline.scaler_type.lower()
        
        if scaler_type == 'standard':
            self.scaler = StandardScaler()
        elif scaler_type == 'minmax':
            self.scaler = MinMaxScaler()
        elif scaler_type == 'robust':
            self.scaler = RobustScaler()
        else:
            raise ValueError(f"Unknown scaler type: {scaler_type}")
        
        self.logger.info(f"Initialized {scaler_type} scaler")
    
    def load_data_from_sql(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Load data from SQL database
        
        Args:
            start_date: Start date for filtering (YYYY-MM-DD)
            end_date: End date for filtering (YYYY-MM-DD)
            
        Returns:
            DataFrame with sensor data
        """
        self.logger.info("Loading data from SQL database...")
        
        try:
            # Create database connection
            db_config = self.config.database
            engine = create_engine(
                f"postgresql://{db_config.user}:{db_config.password}@"
                f"{db_config.host}:{db_config.port}/{db_config.database}"
            )
            
            # Build query
            query = f"SELECT TransactionTime, Value FROM {db_config.table_name}"
            
            if start_date and end_date:
                query += f" WHERE TransactionTime BETWEEN '{start_date}' AND '{end_date}'"
            elif start_date:
                query += f" WHERE TransactionTime >= '{start_date}'"
            elif end_date:
                query += f" WHERE TransactionTime <= '{end_date}'"
            
            query += " ORDER BY TransactionTime"
            
            # Load data
            df = pd.read_sql(query, engine)
            
            self.logger.info(f"Loaded {len(df)} records from database")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading data from SQL: {e}")
            raise
    
    def load_data_from_csv(self, filepath: str) -> pd.DataFrame:
        """
        Load data from CSV file
        
        Args:
            filepath: Path to CSV file
            
        Returns:
            DataFrame with sensor data
        """
        self.logger.info(f"Loading data from CSV: {filepath}")
        
        try:
            df = pd.read_csv(filepath)
            validate_data(df, ['TransactionTime', 'Value'])
            self.logger.info(f"Loaded {len(df)} records from CSV")
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading CSV: {e}")
            raise
    
    def preprocess_data(
        self,
        df: pd.DataFrame,
        handle_missing: str = 'interpolate',
        remove_outliers: bool = True
    ) -> pd.DataFrame:
        """
        Preprocess sensor data
        
        Args:
            df: Raw dataframe
            handle_missing: Method for handling missing values ('drop', 'interpolate', 'forward_fill')
            remove_outliers: Whether to remove outliers
            
        Returns:
            Preprocessed dataframe
        """
        self.logger.info("Preprocessing data...")
        
        df = df.copy()
        
        # Convert TransactionTime to datetime
        df['TransactionTime'] = pd.to_datetime(df['TransactionTime'])
        
        # Sort by time
        df = df.sort_values('TransactionTime').reset_index(drop=True)
        
        # Remove duplicates
        initial_len = len(df)
        df = df.drop_duplicates(subset=['TransactionTime'], keep='first')
        if len(df) < initial_len:
            self.logger.warning(f"Removed {initial_len - len(df)} duplicate timestamps")
        
        # Handle missing values
        missing_count = df['Value'].isnull().sum()
        if missing_count > 0:
            self.logger.warning(f"Found {missing_count} missing values")
            
            if handle_missing == 'drop':
                df = df.dropna(subset=['Value'])
            elif handle_missing == 'interpolate':
                df['Value'] = df['Value'].interpolate(method='time')
            elif handle_missing == 'forward_fill':
                df['Value'] = df['Value'].fillna(method='ffill').fillna(method='bfill')
            else:
                raise ValueError(f"Unknown missing value method: {handle_missing}")
        
        # Remove outliers using IQR method
        if remove_outliers:
            Q1 = df['Value'].quantile(0.25)
            Q3 = df['Value'].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 3 * IQR
            upper_bound = Q3 + 3 * IQR
            
            outliers = (df['Value'] < lower_bound) | (df['Value'] > upper_bound)
            outlier_count = outliers.sum()
            
            if outlier_count > 0:
                self.logger.warning(f"Removing {outlier_count} outliers")
                df = df[~outliers]
        
        # Resample to regular intervals (hourly)
        df = df.set_index('TransactionTime')
        df = df.resample('h').mean()
        df = df.interpolate(method='time')
        df = df.reset_index()
        
        self.logger.info(f"Preprocessed data: {len(df)} records")
        
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create engineered features
        
        Args:
            df: Preprocessed dataframe
            
        Returns:
            DataFrame with engineered features
        """
        self.logger.info("Engineering features...")
        
        df = df.copy()
        
        # Time-based features
        if self.config.data_pipeline.add_time_features:
            df['hour'] = df['TransactionTime'].dt.hour
            df['day_of_week'] = df['TransactionTime'].dt.dayofweek
            df['day_of_month'] = df['TransactionTime'].dt.day
            df['month'] = df['TransactionTime'].dt.month
            df['quarter'] = df['TransactionTime'].dt.quarter
            df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
            
            # Cyclical encoding for hour and day_of_week
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
            df['dow_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['dow_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        # Rolling statistics
        for window in self.config.data_pipeline.rolling_windows:
            df[f'rolling_mean_{window}h'] = df['Value'].rolling(window=window, min_periods=1).mean()
            df[f'rolling_std_{window}h'] = df['Value'].rolling(window=window, min_periods=1).std()
            df[f'rolling_min_{window}h'] = df['Value'].rolling(window=window, min_periods=1).min()
            df[f'rolling_max_{window}h'] = df['Value'].rolling(window=window, min_periods=1).max()
        
        # Lag features
        for lag in [1, 2, 3, 6, 12, 24]:
            df[f'lag_{lag}h'] = df['Value'].shift(lag)
        
        # Rate of change
        df['value_change'] = df['Value'].diff()
        df['value_pct_change'] = df['Value'].pct_change()
        
        # Exponential weighted moving average
        df['ewm_12h'] = df['Value'].ewm(span=12, adjust=False).mean()
        df['ewm_24h'] = df['Value'].ewm(span=24, adjust=False).mean()
        
        # Drop rows with NaN created by feature engineering
        initial_len = len(df)
        df = df.dropna()
        dropped = initial_len - len(df)
        if dropped > 0:
            self.logger.info(f"Dropped {dropped} rows due to NaN from feature engineering")
        
        self.logger.info(f"Created {len(df.columns) - 2} features")
        
        return df
    
    def create_sequences(
        self,
        df: pd.DataFrame,
        fit_scaler: bool = True
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Create sequences for LSTM training
        
        Args:
            df: DataFrame with features
            fit_scaler: Whether to fit the scaler (True for training, False for inference)
            
        Returns:
            Tuple of (X sequences, y targets, timestamps)
        """
        self.logger.info("Creating sequences...")
        
        # Extract feature columns (exclude TransactionTime and Value)
        # feature_cols = [col for col in df.columns if col not in ['TransactionTime', 'Value']]
        # self.feature_columns = feature_cols

        ##==========================================================================
        ## This is the proper way to use in production with Value Column only
        feature_cols = [col for col in df.columns if col in ['Value']]
        self.feature_columns = feature_cols
        
        # Store timestamps
        timestamps = df['TransactionTime'].values
        
        # Prepare features and target
        features = df[feature_cols].values
        target = df['Value'].values
        
        # Scale features
        if fit_scaler:
            features_scaled = self.scaler.fit_transform(features)
            self.logger.info("Fitted scaler on features")
        else:
            features_scaled = self.scaler.transform(features)
        
        # Create sequences
        sequence_length = self.config.data_pipeline.sequence_length
        forecast_horizon = self.config.data_pipeline.forecast_horizon
        
        X, y, ts = [], [], []
        
        for i in range(len(features_scaled) - sequence_length - forecast_horizon + 1):
            X.append(features_scaled[i:i + sequence_length])
            y.append(target[i + sequence_length + forecast_horizon - 1])
            ts.append(timestamps[i + sequence_length + forecast_horizon - 1])
        
        X = np.array(X)
        y = np.array(y)
        ts = np.array(ts)
        
        self.logger.info(f"Created {len(X)} sequences with shape {X.shape}")
        
        return X, y, ts
    
    def split_data(
        self,
        X: np.ndarray,
        y: np.ndarray,
        timestamps: np.ndarray
    ) -> Dict[str, Any]:
        """
        Split data into train, validation, and test sets
        
        Args:
            X: Input sequences
            y: Target values
            timestamps: Timestamps
            
        Returns:
            Dictionary with train, validation, and test sets
        """
        self.logger.info("Splitting data...")
        
        train_ratio = self.config.data_pipeline.train_ratio
        val_ratio = self.config.data_pipeline.validation_ratio
        
        # Calculate split indices
        n_samples = len(X)
        train_size = int(n_samples * train_ratio)
        val_size = int(n_samples * val_ratio)
        
        # Split data (time-series split - no shuffling)
        X_train = X[:train_size]
        y_train = y[:train_size]
        ts_train = timestamps[:train_size]
        
        X_val = X[train_size:train_size + val_size]
        y_val = y[train_size:train_size + val_size]
        ts_val = timestamps[train_size:train_size + val_size]
        
        X_test = X[train_size + val_size:]
        y_test = y[train_size + val_size:]
        ts_test = timestamps[train_size + val_size:]
        
        self.logger.info(f"Train: {len(X_train)}, Validation: {len(X_val)}, Test: {len(X_test)}")
        
        return {
            'X_train': X_train,
            'y_train': y_train,
            'ts_train': ts_train,
            'X_val': X_val,
            'y_val': y_val,
            'ts_val': ts_val,
            'X_test': X_test,
            'y_test': y_test,
            'ts_test': ts_test
        }
    
    def save_scaler(self, filepath: str):
        """Save fitted scaler"""
        with open(filepath, 'wb') as f:
            pickle.dump(self.scaler, f)
        self.logger.info(f"Scaler saved to {filepath}")
    
    def load_scaler(self, filepath: str):
        """Load fitted scaler"""
        with open(filepath, 'rb') as f:
            self.scaler = pickle.load(f)
        self.logger.info(f"Scaler loaded from {filepath}")
    
    def save_feature_columns(self, filepath: str):
        """Save feature column names"""
        with open(filepath, 'w') as f:
            f.write('\n'.join(self.feature_columns))
        self.logger.info(f"Feature columns saved to {filepath}")
    
    def load_feature_columns(self, filepath: str):
        """Load feature column names"""
        with open(filepath, 'r') as f:
            self.feature_columns = [line.strip() for line in f]
        self.logger.info(f"Feature columns loaded from {filepath}")
    
    def run_pipeline(
        self,
        data_source: str,
        source_path: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run the complete data pipeline
        
        Args:
            data_source: 'sql' or 'csv'
            source_path: Path to CSV file (if data_source is 'csv')
            start_date: Start date for SQL query
            end_date: End date for SQL query
            
        Returns:
            Dictionary with processed data splits
        """
        self.logger.info("Running data pipeline...")
        
        # Load data
        if data_source == 'sql':
            df = self.load_data_from_sql(start_date, end_date)
        elif data_source == 'csv':
            if not source_path:
                raise ValueError("source_path required for CSV data source")
            df = self.load_data_from_csv(source_path)
        else:
            raise ValueError(f"Unknown data source: {data_source}")
        
        # Preprocess
        df = self.preprocess_data(df)
        
        # Engineer features
        #df = self.engineer_features(df)
        
        # Save processed data
        processed_data_path = os.path.join(self.config.data_dir, 'processed_data.csv')
        df.to_csv(processed_data_path, index=False)
        self.logger.info(f"Saved processed data to {processed_data_path}")
        
        # Create sequences
        X, y, timestamps = self.create_sequences(df, fit_scaler=True)
        
        # Split data
        data_splits = self.split_data(X, y, timestamps)
        
        # Save scaler and feature columns
        scaler_path = os.path.join(self.config.model_dir, 'scaler.pkl')
        features_path = os.path.join(self.config.model_dir, 'feature_columns.txt')
        self.save_scaler(scaler_path)
        self.save_feature_columns(features_path)
        
        self.logger.info("Data pipeline completed successfully")
        
        return data_splits
