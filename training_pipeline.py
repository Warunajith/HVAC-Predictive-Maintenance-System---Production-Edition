"""
Training Pipeline with Hyperparameter Tuning for HVAC Predictive Maintenance
"""
import numpy as np
import logging
import os
import json
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

import optuna
from optuna.pruners import MedianPruner
from optuna.samplers import TPESampler

from config import Config
from model import LSTMModel, BidirectionalLSTMModel
from utils import calculate_metrics, plot_training_history, plot_predictions, save_metrics, print_model_summary


class TrainingPipeline:
    """
    Training pipeline with hyperparameter tuning
    """
    
    def __init__(self, config: Config):
        """
        Initialize training pipeline
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = logging.getLogger("HVAC_Maintenance.TrainingPipeline")
        self.best_model = None
        self.best_params = None
        self.training_history = None
    
    def _create_optuna_objective(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
        input_shape: Tuple[int, int]
    ):
        """
        Create Optuna objective function
        
        Args:
            X_train, y_train, X_val, y_val: Training and validation data
            input_shape: Input shape for the model
            
        Returns:
            Objective function for Optuna
        """
        def objective(trial):
            """Optuna objective function"""
            
            # Suggest hyperparameters
            n_lstm_layers = trial.suggest_int('n_lstm_layers', 2, 4)
            lstm_units = [
                trial.suggest_int(f'lstm_units_{i}', 
                                 self.config.hyperparameter_tuning.lstm_units_range[0],
                                 self.config.hyperparameter_tuning.lstm_units_range[1])
                for i in range(n_lstm_layers)
            ]
            
            n_dense_layers = trial.suggest_int('n_dense_layers', 1, 3)
            dense_units = [
                trial.suggest_int(f'dense_units_{i}', 16, 128)
                for i in range(n_dense_layers)
            ]
            
            dropout_rate = trial.suggest_float(
                'dropout_rate',
                self.config.hyperparameter_tuning.dropout_range[0],
                self.config.hyperparameter_tuning.dropout_range[1]
            )
            
            recurrent_dropout = trial.suggest_float(
                'recurrent_dropout',
                self.config.hyperparameter_tuning.dropout_range[0],
                self.config.hyperparameter_tuning.dropout_range[1]
            )
            
            learning_rate = trial.suggest_float(
                'learning_rate',
                self.config.hyperparameter_tuning.learning_rate_range[0],
                self.config.hyperparameter_tuning.learning_rate_range[1],
                log=True
            )
            
            batch_size = trial.suggest_categorical(
                'batch_size',
                self.config.hyperparameter_tuning.batch_size_choices
            )
            
            # Build and train model
            lstm_model = LSTMModel(self.config)
            lstm_model.build_model(
                input_shape=input_shape,
                lstm_units=lstm_units,
                dense_units=dense_units,
                dropout_rate=dropout_rate,
                recurrent_dropout=recurrent_dropout,
                learning_rate=learning_rate
            )
            
            # Train with pruning callback
            pruning_callback = optuna.integration.TFKerasPruningCallback(
                trial, 'val_loss'
            )
            
            callbacks = lstm_model.create_callbacks()
            callbacks.append(pruning_callback)
            
            history = lstm_model.train(
                X_train, y_train,
                X_val, y_val,
                batch_size=batch_size,
                epochs=50,  # Reduced for tuning
                callbacks=callbacks
            )
            
            # Return best validation loss
            best_val_loss = min(history.history['val_loss'])
            
            return best_val_loss
        
        return objective
    
    def tune_hyperparameters(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray
    ) -> Dict[str, Any]:
        """
        Perform hyperparameter tuning using Optuna
        
        Args:
            X_train, y_train: Training data
            X_val, y_val: Validation data
            
        Returns:
            Dictionary with best parameters
        """
        self.logger.info("Starting hyperparameter tuning with Optuna...")
        
        input_shape = (X_train.shape[1], X_train.shape[2])
        
        # Create study
        study = optuna.create_study(
            direction='minimize',
            sampler=TPESampler(seed=self.config.random_seed),
            pruner=MedianPruner(n_startup_trials=5, n_warmup_steps=10)
        )
        
        # Create objective
        objective = self._create_optuna_objective(
            X_train, y_train, X_val, y_val, input_shape
        )
        
        # Optimize
        study.optimize(
            objective,
            n_trials=self.config.hyperparameter_tuning.n_trials,
            timeout=self.config.hyperparameter_tuning.timeout,
            show_progress_bar=True
        )
        
        # Get best parameters
        best_params = study.best_params
        self.best_params = best_params
        
        self.logger.info(f"Best trial: {study.best_trial.number}")
        self.logger.info(f"Best validation loss: {study.best_value:.6f}")
        self.logger.info(f"Best parameters: {json.dumps(best_params, indent=2)}")
        
        # Save study results
        study_results_path = os.path.join(
            self.config.results_dir,
            f'optuna_study_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        )
        
        with open(study_results_path, 'w') as f:
            json.dump({
                'best_params': best_params,
                'best_value': study.best_value,
                'n_trials': len(study.trials),
                'study_name': study.study_name
            }, f, indent=4)
        
        self.logger.info(f"Study results saved to {study_results_path}")
        
        return best_params
    
    def train_with_best_params(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
        params: Optional[Dict[str, Any]] = None,
        use_bidirectional: bool = False
    ) -> LSTMModel:
        """
        Train model with best parameters
        
        Args:
            X_train, y_train: Training data
            X_val, y_val: Validation data
            params: Hyperparameters (if None, uses config defaults)
            use_bidirectional: Whether to use bidirectional LSTM
            
        Returns:
            Trained model
        """
        self.logger.info("Training final model with best parameters...")
        
        input_shape = (X_train.shape[1], X_train.shape[2])
        
        # Extract parameters
        if params is None:
            # Use config defaults
            lstm_units = self.config.model.lstm_units
            dense_units = self.config.model.dense_units
            dropout_rate = self.config.model.dropout_rate
            recurrent_dropout = self.config.model.recurrent_dropout
            learning_rate = self.config.model.learning_rate
            batch_size = self.config.model.batch_size
        else:
            # Use tuned parameters
            n_lstm_layers = params.get('n_lstm_layers', 3)
            lstm_units = [params.get(f'lstm_units_{i}', 64) for i in range(n_lstm_layers)]
            
            n_dense_layers = params.get('n_dense_layers', 2)
            dense_units = [params.get(f'dense_units_{i}', 32) for i in range(n_dense_layers)]
            
            dropout_rate = params.get('dropout_rate', 0.2)
            recurrent_dropout = params.get('recurrent_dropout', 0.2)
            learning_rate = params.get('learning_rate', 0.001)
            batch_size = params.get('batch_size', 32)
        
        # Build model
        if use_bidirectional:
            lstm_model = BidirectionalLSTMModel(self.config)
        else:
            lstm_model = LSTMModel(self.config)
        
        lstm_model.build_model(
            input_shape=input_shape,
            lstm_units=lstm_units,
            dense_units=dense_units,
            dropout_rate=dropout_rate,
            recurrent_dropout=recurrent_dropout,
            learning_rate=learning_rate
        )
        
        # Train model
        callbacks = lstm_model.create_callbacks()
        
        history = lstm_model.train(
            X_train, y_train,
            X_val, y_val,
            batch_size=batch_size,
            epochs=self.config.model.epochs,
            callbacks=callbacks
        )
        
        self.best_model = lstm_model
        self.training_history = history
        
        # Plot training history
        history_plot_path = os.path.join(
            self.config.results_dir,
            f'training_history_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        )
        plot_training_history(history, history_plot_path)
        
        return lstm_model
    
    def evaluate_model(
        self,
        model: LSTMModel,
        X_test: np.ndarray,
        y_test: np.ndarray,
        ts_test: Optional[np.ndarray] = None,
        save_results: bool = True
    ) -> Dict[str, float]:
        """
        Evaluate trained model
        
        Args:
            model: Trained model
            X_test, y_test: Test data
            ts_test: Test timestamps
            save_results: Whether to save results
            
        Returns:
            Dictionary of evaluation metrics
        """
        self.logger.info("Evaluating model on test set...")
        
        # Make predictions
        y_pred = model.predict(X_test)
        
        # Calculate metrics
        metrics = calculate_metrics(y_test, y_pred)
        
        # Print metrics
        print_model_summary(metrics, self.logger)
        
        # Plot predictions
        if save_results:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save metrics
            metrics_path = os.path.join(
                self.config.results_dir,
                f'test_metrics_{timestamp}.json'
            )
            save_metrics(metrics, metrics_path)
            
            # Save predictions plot
            plot_path = os.path.join(
                self.config.results_dir,
                f'test_predictions_{timestamp}.png'
            )
            plot_predictions(y_test, y_pred, ts_test, 
                           "Test Set: Predictions vs Actual", plot_path)
            
            # Save predictions to CSV
            predictions_csv = os.path.join(
                self.config.results_dir,
                f'test_predictions_{timestamp}.csv'
            )
            
            import pandas as pd
            pred_df = pd.DataFrame({
                'timestamp': ts_test if ts_test is not None else range(len(y_test)),
                'actual': y_test,
                'predicted': y_pred,
                'residual': y_test - y_pred
            })
            pred_df.to_csv(predictions_csv, index=False)
            self.logger.info(f"Predictions saved to {predictions_csv}")
        
        return metrics
    
    def run_full_training_pipeline(
        self,
        data_splits: Dict[str, Any],
        tune_hyperparameters: bool = True,
        use_bidirectional: bool = False
    ) -> Tuple[LSTMModel, Dict[str, float]]:
        """
        Run complete training pipeline
        
        Args:
            data_splits: Dictionary with train/val/test splits
            tune_hyperparameters: Whether to perform hyperparameter tuning
            use_bidirectional: Whether to use bidirectional LSTM
            
        Returns:
            Tuple of (trained_model, test_metrics)
        """
        self.logger.info("Running full training pipeline...")
        
        # Extract data
        X_train = data_splits['X_train']
        y_train = data_splits['y_train']
        X_val = data_splits['X_val']
        y_val = data_splits['y_val']
        X_test = data_splits['X_test']
        y_test = data_splits['y_test']
        ts_test = data_splits['ts_test']
        
        # Hyperparameter tuning (optional)
        best_params = None
        if tune_hyperparameters:
            best_params = self.tune_hyperparameters(X_train, y_train, X_val, y_val)
        
        # Train final model
        model = self.train_with_best_params(
            X_train, y_train, X_val, y_val,
            params=best_params,
            use_bidirectional=use_bidirectional
        )
        
        # Evaluate model
        test_metrics = self.evaluate_model(model, X_test, y_test, ts_test)
        
        # Save final model
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_path = os.path.join(
            self.config.model_dir,
            f'final_model_{timestamp}.h5'
        )
        model.save_model(model_path)
        
        # Save model configuration
        config_path = os.path.join(
            self.config.model_dir,
            f'model_config_{timestamp}.json'
        )
        
        model_config = {
            'input_shape': [X_train.shape[1], X_train.shape[2]],
            'hyperparameters': best_params if best_params else self.config.model.__dict__,
            'use_bidirectional': use_bidirectional,
            'test_metrics': test_metrics,
            'training_samples': len(X_train),
            'validation_samples': len(X_val),
            'test_samples': len(X_test)
        }
        
        with open(config_path, 'w') as f:
            json.dump(model_config, f, indent=4)
        
        self.logger.info(f"Model configuration saved to {config_path}")
        self.logger.info("Training pipeline completed successfully!")
        
        return model, test_metrics
