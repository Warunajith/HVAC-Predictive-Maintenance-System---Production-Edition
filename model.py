"""
LSTM Model Architecture for HVAC Predictive Maintenance
"""
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models, regularizers
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau, TensorBoard
import logging
import os
from typing import Optional, List, Tuple
from datetime import datetime

from config import Config


class LSTMModel:
    """
    LSTM model for time series prediction
    """
    
    def __init__(self, config: Config):
        """
        Initialize LSTM model
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = logging.getLogger("HVAC_Maintenance.LSTMModel")
        self.model = None
        self.history = None
    
    def build_model(
        self,
        input_shape: Tuple[int, int],
        lstm_units: Optional[List[int]] = None,
        dense_units: Optional[List[int]] = None,
        dropout_rate: Optional[float] = None,
        recurrent_dropout: Optional[float] = None,
        learning_rate: Optional[float] = None
    ) -> keras.Model:
        """
        Build LSTM model architecture
        
        Args:
            input_shape: Shape of input sequences (sequence_length, n_features)
            lstm_units: List of units for each LSTM layer
            dense_units: List of units for each dense layer
            dropout_rate: Dropout rate
            recurrent_dropout: Recurrent dropout rate
            learning_rate: Learning rate
            
        Returns:
            Compiled Keras model
        """
        self.logger.info("Building LSTM model...")
        
        # Use config values if not provided
        lstm_units = lstm_units or self.config.model.lstm_units
        dense_units = dense_units or self.config.model.dense_units
        dropout_rate = dropout_rate if dropout_rate is not None else self.config.model.dropout_rate
        recurrent_dropout = recurrent_dropout if recurrent_dropout is not None else self.config.model.recurrent_dropout
        learning_rate = learning_rate if learning_rate is not None else self.config.model.learning_rate
        
        # Input layer
        inputs = layers.Input(shape=input_shape, name='input_layer')
        x = inputs
        
        # LSTM layers
        for i, units in enumerate(lstm_units):
            return_sequences = i < len(lstm_units) - 1  # Return sequences for all but last LSTM
            
            x = layers.LSTM(
                units,
                return_sequences=return_sequences,
                dropout=dropout_rate,
                recurrent_dropout=recurrent_dropout,
                kernel_regularizer=regularizers.l2(0.001),
                name=f'lstm_{i+1}'
            )(x)
            
            # Batch normalization
            x = layers.BatchNormalization(name=f'bn_lstm_{i+1}')(x)
        
        # Dense layers
        for i, units in enumerate(dense_units):
            x = layers.Dense(
                units,
                activation='relu',
                kernel_regularizer=regularizers.l2(0.001),
                name=f'dense_{i+1}'
            )(x)
            
            x = layers.Dropout(dropout_rate, name=f'dropout_dense_{i+1}')(x)
            x = layers.BatchNormalization(name=f'bn_dense_{i+1}')(x)
        
        # Output layer
        outputs = layers.Dense(1, activation='linear', name='output_layer')(x)
        
        # Create model
        model = models.Model(inputs=inputs, outputs=outputs, name='HVAC_LSTM_Model')
        
        # Compile model
        optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
        
        model.compile(
            optimizer=optimizer,
            loss='mse',
            metrics=[
                'mae',
                keras.metrics.RootMeanSquaredError(name='rmse')
            ]
        )
        
        # Log model summary
        self.logger.info(f"Model architecture:")
        model.summary(print_fn=lambda x: self.logger.info(x))
        
        self.model = model
        return model
    
    def create_callbacks(
        self,
        checkpoint_dir: Optional[str] = None,
        tensorboard_log_dir: Optional[str] = None
    ) -> List[keras.callbacks.Callback]:
        """
        Create training callbacks
        
        Args:
            checkpoint_dir: Directory to save model checkpoints
            tensorboard_log_dir: Directory for TensorBoard logs
            
        Returns:
            List of callbacks
        """
        callbacks = []
        
        # Early stopping
        early_stopping = EarlyStopping(
            monitor='val_loss',
            patience=self.config.model.early_stopping_patience,
            restore_best_weights=True,
            verbose=1,
            mode='min'
        )
        callbacks.append(early_stopping)
        self.logger.info(f"Added EarlyStopping callback (patience={self.config.model.early_stopping_patience})")
        
        # Model checkpoint
        if checkpoint_dir is None:
            checkpoint_dir = self.config.model.checkpoint_dir
        
        os.makedirs(checkpoint_dir, exist_ok=True)
        
        checkpoint_path = os.path.join(
            checkpoint_dir,
            'model_epoch_{epoch:03d}_val_loss_{val_loss:.4f}.h5'
        )
        
        model_checkpoint = ModelCheckpoint(
            filepath=checkpoint_path,
            monitor='val_loss',
            save_best_only=self.config.model.save_best_only,
            save_weights_only=False,
            mode='min',
            verbose=1
        )
        callbacks.append(model_checkpoint)
        self.logger.info(f"Added ModelCheckpoint callback (dir={checkpoint_dir})")
        
        # Reduce learning rate on plateau
        reduce_lr = ReduceLROnPlateau(
            monitor='val_loss',
            factor=self.config.model.reduce_lr_factor,
            patience=self.config.model.reduce_lr_patience,
            min_lr=1e-7,
            verbose=1,
            mode='min'
        )
        callbacks.append(reduce_lr)
        self.logger.info(f"Added ReduceLROnPlateau callback (patience={self.config.model.reduce_lr_patience})")
        
        # TensorBoard
        if tensorboard_log_dir is None:
            tensorboard_log_dir = os.path.join(self.config.log_dir, 'tensorboard')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        tensorboard_dir = os.path.join(tensorboard_log_dir, timestamp)
        os.makedirs(tensorboard_dir, exist_ok=True)
        
        tensorboard = TensorBoard(
            log_dir=tensorboard_dir,
            histogram_freq=1,
            write_graph=True,
            update_freq='epoch'
        )
        callbacks.append(tensorboard)
        self.logger.info(f"Added TensorBoard callback (dir={tensorboard_dir})")
        
        return callbacks
    
    def train(
        self,
        X_train,
        y_train,
        X_val,
        y_val,
        batch_size: Optional[int] = None,
        epochs: Optional[int] = None,
        callbacks: Optional[List] = None
    ) -> keras.callbacks.History:
        """
        Train the model
        
        Args:
            X_train: Training sequences
            y_train: Training targets
            X_val: Validation sequences
            y_val: Validation targets
            batch_size: Batch size
            epochs: Number of epochs
            callbacks: List of callbacks
            
        Returns:
            Training history
        """
        if self.model is None:
            raise ValueError("Model not built. Call build_model() first.")
        
        batch_size = batch_size or self.config.model.batch_size
        epochs = epochs or self.config.model.epochs
        
        if callbacks is None:
            callbacks = self.create_callbacks()
        
        self.logger.info(f"Starting training: {epochs} epochs, batch size {batch_size}")
        self.logger.info(f"Training samples: {len(X_train)}, Validation samples: {len(X_val)}")
        
        history = self.model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            batch_size=batch_size,
            epochs=epochs,
            callbacks=callbacks,
            verbose=1
        )
        
        self.history = history
        self.logger.info("Training completed")
        
        return history
    
    def predict(self, X):
        """
        Make predictions
        
        Args:
            X: Input sequences
            
        Returns:
            Predictions
        """
        if self.model is None:
            raise ValueError("Model not loaded or built")
        
        predictions = self.model.predict(X, verbose=0)
        return predictions.flatten()
    
    def evaluate(self, X, y) -> dict:
        """
        Evaluate model performance
        
        Args:
            X: Input sequences
            y: True targets
            
        Returns:
            Dictionary of metrics
        """
        if self.model is None:
            raise ValueError("Model not loaded or built")
        
        self.logger.info("Evaluating model...")
        
        results = self.model.evaluate(X, y, verbose=0, return_dict=True)
        
        self.logger.info(f"Evaluation results: {results}")
        
        return results
    
    def save_model(self, filepath: str):
        """
        Save model to file
        
        Args:
            filepath: Path to save the model
        """
        if self.model is None:
            raise ValueError("No model to save")
        
        self.model.save(filepath)
        self.logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """
        Load model from file
        
        Args:
            filepath: Path to the saved model
        """
        self.model = keras.models.load_model(filepath,compile=False)
        self.logger.info(f"Model loaded from {filepath}")
    
    def get_model_summary(self) -> str:
        """
        Get model summary as string
        
        Returns:
            Model summary string
        """
        if self.model is None:
            return "No model built"
        
        summary_list = []
        self.model.summary(print_fn=lambda x: summary_list.append(x))
        return '\n'.join(summary_list)
    
    def get_trainable_params(self) -> int:
        """
        Get number of trainable parameters
        
        Returns:
            Number of trainable parameters
        """
        if self.model is None:
            return 0
        
        return self.model.count_params()


class BidirectionalLSTMModel(LSTMModel):
    """
    Bidirectional LSTM model variant
    """
    
    def build_model(
        self,
        input_shape: Tuple[int, int],
        lstm_units: Optional[List[int]] = None,
        dense_units: Optional[List[int]] = None,
        dropout_rate: Optional[float] = None,
        recurrent_dropout: Optional[float] = None,
        learning_rate: Optional[float] = None
    ) -> keras.Model:
        """
        Build Bidirectional LSTM model architecture
        """
        self.logger.info("Building Bidirectional LSTM model...")
        
        lstm_units = lstm_units or self.config.model.lstm_units
        dense_units = dense_units or self.config.model.dense_units
        dropout_rate = dropout_rate if dropout_rate is not None else self.config.model.dropout_rate
        recurrent_dropout = recurrent_dropout if recurrent_dropout is not None else self.config.model.recurrent_dropout
        learning_rate = learning_rate if learning_rate is not None else self.config.model.learning_rate
        
        inputs = layers.Input(shape=input_shape, name='input_layer')
        x = inputs
        
        # Bidirectional LSTM layers
        for i, units in enumerate(lstm_units):
            return_sequences = i < len(lstm_units) - 1
            
            x = layers.Bidirectional(
                layers.LSTM(
                    units,
                    return_sequences=return_sequences,
                    dropout=dropout_rate,
                    recurrent_dropout=recurrent_dropout,
                    kernel_regularizer=regularizers.l2(0.001),
                    name=f'lstm_{i+1}'
                ),
                name=f'bidirectional_{i+1}'
            )(x)
            
            x = layers.BatchNormalization(name=f'bn_lstm_{i+1}')(x)
        
        # Dense layers
        for i, units in enumerate(dense_units):
            x = layers.Dense(
                units,
                activation='relu',
                kernel_regularizer=regularizers.l2(0.001),
                name=f'dense_{i+1}'
            )(x)
            
            x = layers.Dropout(dropout_rate, name=f'dropout_dense_{i+1}')(x)
            x = layers.BatchNormalization(name=f'bn_dense_{i+1}')(x)
        
        outputs = layers.Dense(1, activation='linear', name='output_layer')(x)
        
        model = models.Model(inputs=inputs, outputs=outputs, name='HVAC_BiLSTM_Model')
        
        optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
        model.compile(
            optimizer=optimizer,
            loss='mse',
            metrics=['mae', keras.metrics.RootMeanSquaredError(name='rmse')]
        )
        
        self.logger.info(f"Bidirectional LSTM model architecture:")
        model.summary(print_fn=lambda x: self.logger.info(x))
        
        self.model = model
        return model
