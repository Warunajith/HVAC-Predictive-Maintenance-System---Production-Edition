"""
Forecasting Pipeline for HVAC Predictive Maintenance
Handles real-time predictions, batch forecasting, and anomaly detection
"""
import numpy as np
import pandas as pd
import logging
import os
import json
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timedelta
from collections import deque

from config import Config
from model import LSTMModel
from data_pipeline import DataPipeline
from utils import (
    detect_anomalies, 
    create_prediction_intervals, 
    plot_predictions,
    calculate_metrics
)


class ForecastingPipeline:
    """
    Forecasting pipeline for predictive maintenance
    """
    
    def __init__(self, config: Config):
        """
        Initialize forecasting pipeline
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = logging.getLogger("HVAC_Maintenance.ForecastingPipeline")
        self.model = None
        self.data_pipeline = None
        self.historical_residuals = []
        self.prediction_buffer = deque(maxlen=config.forecasting.buffer_size)
    
    def load_model(self, model_path: str):
        """
        Load trained model
        
        Args:
            model_path: Path to saved model
        """
        self.logger.info(f"Loading model from {model_path}")
        self.model = LSTMModel(self.config)
        self.model.load_model(model_path)
        self.logger.info("Model loaded successfully")
    
    def load_data_pipeline(self, scaler_path: str, features_path: str):
        """
        Load data pipeline components
        
        Args:
            scaler_path: Path to saved scaler
            features_path: Path to feature columns file
        """
        self.logger.info("Loading data pipeline components...")
        self.data_pipeline = DataPipeline(self.config)
        self.data_pipeline.load_scaler(scaler_path)
        self.data_pipeline.load_feature_columns(features_path)
        self.logger.info("Data pipeline components loaded")
    
    def preprocess_for_prediction(self, df: pd.DataFrame) -> np.ndarray:
        """
        Preprocess data for prediction
        
        Args:
            df: Raw dataframe with TransactionTime and Value columns
            
        Returns:
            Preprocessed sequences ready for prediction
        """
        # Preprocess data
        df = self.data_pipeline.preprocess_data(df, handle_missing='interpolate', remove_outliers=False)
        
        # Engineer features
        #df = self.data_pipeline.engineer_features(df)
        
        # Create sequences (without fitting scaler)
        X, y, timestamps = self.data_pipeline.create_sequences(df, fit_scaler=False)
        
        return X, y, timestamps
    
    def predict_single(self, X: np.ndarray) -> Tuple[float, float, float]:
        """
        Make single prediction with confidence intervals
        
        Args:
            X: Input sequence
            
        Returns:
            Tuple of (prediction, lower_bound, upper_bound)
        """
        if self.model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Make prediction
        prediction = self.model.predict(X.reshape(1, X.shape[0], X.shape[1]))[0]
        
        # Calculate prediction intervals
        if len(self.historical_residuals) > 0:
            lower, upper = create_prediction_intervals(
                np.array([prediction]),
                np.array(self.historical_residuals),
                confidence=self.config.forecasting.prediction_interval
            )
            return prediction, lower[0], upper[0]
        else:
            # No historical residuals yet, use simple estimate
            std = prediction * 0.1  # 10% of prediction as rough estimate
            margin = 1.96 * std  # 95% confidence interval
            return prediction, prediction - margin, prediction + margin
    
    def predict_batch(
        self,
        X: np.ndarray,
        timestamps: Optional[np.ndarray] = None
    ) -> pd.DataFrame:
        """
        Make batch predictions
        
        Args:
            X: Input sequences
            timestamps: Optional timestamps for predictions
            
        Returns:
            DataFrame with predictions and confidence intervals
        """
        if self.model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        self.logger.info(f"Making batch predictions for {len(X)} sequences...")
        
        # Make predictions
        predictions = self.model.predict(X)
        
        # Calculate prediction intervals
        if len(self.historical_residuals) > 0:
            lower_bounds, upper_bounds = create_prediction_intervals(
                predictions,
                np.array(self.historical_residuals),
                confidence=self.config.forecasting.prediction_interval
            )
        else:
            # Fallback if no residuals
            std = predictions * 0.1
            margin = 1.96 * std
            lower_bounds = predictions - margin
            upper_bounds = predictions + margin
        
        # Create results dataframe
        results = pd.DataFrame({
            'timestamp': timestamps if timestamps is not None else range(len(predictions)),
            'prediction': predictions,
            'lower_bound': lower_bounds,
            'upper_bound': upper_bounds,
            'confidence_interval_width': upper_bounds - lower_bounds
        })
        
        self.logger.info("Batch predictions completed")
        
        return results
    
    def detect_anomalies_in_predictions(
        self,
        predictions: np.ndarray,
        actual_values: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """
        Detect anomalies in predictions
        
        Args:
            predictions: Predicted values
            actual_values: Actual values (if available)
            
        Returns:
            Tuple of (anomaly_mask, anomaly_scores, anomaly_report)
        """
        self.logger.info("Detecting anomalies...")
        
        # Detect anomalies in predictions
        pred_anomaly_mask, pred_anomaly_scores = detect_anomalies(
            predictions,
            threshold=self.config.data_pipeline.anomaly_threshold,
            method='zscore'
        )
        
        anomaly_report = {
            'total_predictions': len(predictions),
            'prediction_anomalies': int(pred_anomaly_mask.sum()),
            'prediction_anomaly_rate': float(pred_anomaly_mask.sum() / len(predictions))
        }
        
        # If actual values provided, also check residuals
        if actual_values is not None:
            residuals = actual_values - predictions
            res_anomaly_mask, res_anomaly_scores = detect_anomalies(
                residuals,
                threshold=self.config.data_pipeline.anomaly_threshold,
                method='zscore'
            )
            
            anomaly_report['residual_anomalies'] = int(res_anomaly_mask.sum())
            anomaly_report['residual_anomaly_rate'] = float(res_anomaly_mask.sum() / len(residuals))
            
            # Combined anomaly detection
            combined_mask = pred_anomaly_mask | res_anomaly_mask
            combined_scores = np.maximum(pred_anomaly_scores, res_anomaly_scores)
            
            anomaly_report['combined_anomalies'] = int(combined_mask.sum())
            anomaly_report['combined_anomaly_rate'] = float(combined_mask.sum() / len(predictions))
            
            return combined_mask, combined_scores, anomaly_report
        
        return pred_anomaly_mask, pred_anomaly_scores, anomaly_report
    
    def forecast_future(
        self,
        last_sequence: np.ndarray,
        n_steps: int = 24,
        method: str = 'recursive'
    ) -> pd.DataFrame:
        """
        Forecast future values
        
        Args:
            last_sequence: Last known sequence
            n_steps: Number of steps to forecast
            method: Forecasting method ('recursive' or 'direct')
            
        Returns:
            DataFrame with forecasted values
        """
        if self.model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        self.logger.info(f"Forecasting {n_steps} steps ahead using {method} method...")
        
        if method == 'recursive':
            return self._forecast_recursive(last_sequence, n_steps)
        elif method == 'direct':
            # For direct method, you would need models trained for each horizon
            raise NotImplementedError("Direct forecasting method not implemented")
        else:
            raise ValueError(f"Unknown forecasting method: {method}")
    
    def _forecast_recursive(
        self,
        last_sequence: np.ndarray,
        n_steps: int
    ) -> pd.DataFrame:
        """
        Recursive multi-step forecasting
        
        Args:
            last_sequence: Last known sequence (sequence_length, n_features)
            n_steps: Number of steps to forecast
            
        Returns:
            DataFrame with forecasts
        """
        forecasts = []
        current_sequence = last_sequence.copy()
        
        for step in range(n_steps):
            # Make prediction
            pred = self.model.predict(current_sequence.reshape(1, *current_sequence.shape))[0]
            forecasts.append(pred)
            
            # Scaling the predicion for adding into the current sequence
            pred_scaled = self.data_pipeline.scaler.transform([[pred]])[0][0]  

            # Update sequence for next prediction
            current_sequence = np.roll(current_sequence, -1, axis=0)
            
            current_sequence[-1, 0] = pred_scaled   
        
        # Create results
        results = pd.DataFrame({
            'forecast_horizon': range(1, n_steps + 1),
            'forecast': forecasts
        })
        
        self.logger.info(f"Recursive forecasting completed: {n_steps} steps")
        
        return results
    
    def update_residuals(self, y_true: np.ndarray, y_pred: np.ndarray):
        """
        Update historical residuals for prediction intervals
        
        Args:
            y_true: True values
            y_pred: Predicted values
        """
        residuals = y_true - y_pred
        self.historical_residuals.extend(residuals.tolist())
        
        # Keep only recent residuals to adapt to changing patterns
        max_residuals = 1000
        if len(self.historical_residuals) > max_residuals:
            self.historical_residuals = self.historical_residuals[-max_residuals:]
        
        self.logger.info(f"Updated residuals. Total: {len(self.historical_residuals)}")
    
    def save_predictions(
        self,
        predictions_df: pd.DataFrame,
        filename: Optional[str] = None
    ):
        """
        Save predictions to file
        
        Args:
            predictions_df: DataFrame with predictions
            filename: Output filename
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"predictions_{timestamp}.csv"
        
        filepath = os.path.join(self.config.forecasting.output_dir, filename)
        predictions_df.to_csv(filepath, index=False)
        self.logger.info(f"Predictions saved to {filepath}")
    
    def generate_maintenance_alerts(
        self,
        predictions_df: pd.DataFrame,
        anomaly_mask: np.ndarray,
        threshold_percentile: float = 95
    ) -> List[Dict[str, Any]]:
        """
        Generate maintenance alerts based on predictions and anomalies
        
        Args:
            predictions_df: DataFrame with predictions
            anomaly_mask: Boolean array of anomalies
            threshold_percentile: Percentile threshold for high values
            
        Returns:
            List of alert dictionaries
        """
        self.logger.info("Generating maintenance alerts...")
        
        alerts = []
        
        # High value alerts
        high_threshold = np.percentile(predictions_df['prediction'], threshold_percentile)
        high_value_indices = predictions_df['prediction'] > high_threshold
        
        for idx in np.where(high_value_indices)[0]:
            alert = {
                'timestamp': predictions_df.iloc[idx]['timestamp'],
                'type': 'HIGH_VALUE',
                'severity': 'MEDIUM',
                'predicted_value': float(predictions_df.iloc[idx]['prediction']),
                'threshold': float(high_threshold),
                'message': f"Predicted value ({predictions_df.iloc[idx]['prediction']:.2f}) exceeds threshold ({high_threshold:.2f})"
            }
            alerts.append(alert)
        
        # Anomaly alerts
        for idx in np.where(anomaly_mask)[0]:
            alert = {
                'timestamp': predictions_df.iloc[idx]['timestamp'],
                'type': 'ANOMALY',
                'severity': 'HIGH',
                'predicted_value': float(predictions_df.iloc[idx]['prediction']),
                'message': f"Anomaly detected in prediction pattern"
            }
            alerts.append(alert)
        
        # Trend alerts (rapid changes)
        if 'prediction' in predictions_df.columns and len(predictions_df) > 1:
            changes = predictions_df['prediction'].diff().abs()
            rapid_change_threshold = changes.quantile(0.95)
            rapid_changes = changes > rapid_change_threshold
            
            for idx in np.where(rapid_changes)[0]:
                if idx > 0:  # Skip first row
                    alert = {
                        'timestamp': predictions_df.iloc[idx]['timestamp'],
                        'type': 'RAPID_CHANGE',
                        'severity': 'MEDIUM',
                        'change': float(changes.iloc[idx]),
                        'threshold': float(rapid_change_threshold),
                        'message': f"Rapid change detected: {changes.iloc[idx]:.2f}"
                    }
                    alerts.append(alert)
        
        self.logger.info(f"Generated {len(alerts)} maintenance alerts")
        
        return alerts
    
    def run_forecasting_pipeline(
        self,
        data_source: str,
        source_path: Optional[str] = None,
        model_path: Optional[str] = None,
        scaler_path: Optional[str] = None,
        features_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run complete forecasting pipeline
        
        Args:
            data_source: 'sql' or 'csv'
            source_path: Path to data file (for CSV)
            model_path: Path to trained model
            scaler_path: Path to fitted scaler
            features_path: Path to feature columns
            
        Returns:
            Dictionary with predictions and alerts
        """
        self.logger.info("Running forecasting pipeline...")
        
        # Load model and data pipeline
        if model_path:
            self.load_model(model_path)
        else:
            # Find latest model
            model_files = [f for f in os.listdir(self.config.model_dir) if f.startswith('final_model_')]
            if not model_files:
                raise ValueError("No model found. Please provide model_path.")
            latest_model = sorted(model_files)[-1]
            model_path = os.path.join(self.config.model_dir, latest_model)
            self.load_model(model_path)
        
        if scaler_path and features_path:
            self.load_data_pipeline(scaler_path, features_path)
        else:
            scaler_path = os.path.join(self.config.model_dir, 'scaler.pkl')
            features_path = os.path.join(self.config.model_dir, 'feature_columns.txt')
            self.load_data_pipeline(scaler_path, features_path)
        
        # Load and preprocess data
        if data_source == 'csv':
            if not source_path:
                raise ValueError("source_path required for CSV data source")
            df = self.data_pipeline.load_data_from_csv(source_path)
        elif data_source == 'sql':
            df = self.data_pipeline.load_data_from_sql()
        else:
            raise ValueError(f"Unknown data source: {data_source}")
        
        # Preprocess and create sequences
        X, y, timestamps = self.preprocess_for_prediction(df)
        
        # Make predictions
        predictions_df = self.predict_batch(X, timestamps)
        
        # Detect anomalies
        if self.config.forecasting.anomaly_detection:
            anomaly_mask, anomaly_scores, anomaly_report = self.detect_anomalies_in_predictions(
                predictions_df['prediction'].values
            )
            
            predictions_df['is_anomaly'] = anomaly_mask
            predictions_df['anomaly_score'] = anomaly_scores
            
            self.logger.info(f"Anomaly detection report: {json.dumps(anomaly_report, indent=2)}")
            
            # Generate alerts
            alerts = self.generate_maintenance_alerts(
                predictions_df,
                anomaly_mask
            )
        else:
            alerts = []
            anomaly_report = {}
        
        # Save predictions
        if self.config.forecasting.save_predictions:
            self.save_predictions(predictions_df)
        
        # Save alerts
        if alerts:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            alerts_path = os.path.join(
                self.config.forecasting.output_dir,
                f"maintenance_alerts_{timestamp}.json"
            )
            with open(alerts_path, 'w') as f:
                json.dump(alerts, f, indent=4, default=str)
            self.logger.info(f"Alerts saved to {alerts_path}")
        
        self.logger.info("Forecasting pipeline completed successfully!")
        
        return {
            'predictions': predictions_df,
            'actual_values':y,
            'alerts': alerts,
            'anomaly_report': anomaly_report,
            'n_predictions': len(predictions_df),
            'n_anomalies': int(anomaly_mask.sum()) if self.config.forecasting.anomaly_detection else 0,
            'n_alerts': len(alerts)
        }
