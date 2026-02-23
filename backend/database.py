"""
Database Models and Schema for HVAC Predictive Maintenance System
Uses SQLAlchemy ORM with PostgreSQL
"""
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, 
    Text, ForeignKey, JSON, Enum as SQLEnum, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import enum

Base = declarative_base()


class PipelineStatus(enum.Enum):
    """Pipeline execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class User(Base):
    """User authentication and profile"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    uploads = relationship("FileUpload", back_populates="user", cascade="all, delete-orphan")
    pipelines = relationship("PipelineExecution", back_populates="user", cascade="all, delete-orphan")


class FileUpload(Base):
    """User file uploads tracking"""
    __tablename__ = 'file_uploads'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # in bytes
    row_count = Column(Integer)
    upload_time = Column(DateTime, default=datetime.utcnow)
    is_processed = Column(Boolean, default=False)
    
    # Relationships
    user = relationship("User", back_populates="uploads")
    pipeline = relationship("PipelineExecution", back_populates="file_upload", uselist=False)


class PipelineExecution(Base):
    """Pipeline execution tracking"""
    __tablename__ = 'pipeline_executions'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    upload_id = Column(Integer, ForeignKey('file_uploads.id'), nullable=False)
    
    # Status tracking
    status = Column(SQLEnum(PipelineStatus), default=PipelineStatus.PENDING)
    current_stage = Column(String(50))  # 'data_preprocessing', 'training', 'forecasting'
    progress_percentage = Column(Float, default=0.0)
    
    # Timestamps
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Stage completion flags
    data_pipeline_completed = Column(Boolean, default=False)
    training_pipeline_completed = Column(Boolean, default=False)
    forecasting_pipeline_completed = Column(Boolean, default=False)
    
    # Error handling
    error_message = Column(Text)
    
    # Relationships
    user = relationship("User", back_populates="pipelines")
    file_upload = relationship("FileUpload", back_populates="pipeline")
    model_metrics = relationship("ModelMetrics", back_populates="pipeline", uselist=False)
    predictions = relationship("Prediction", back_populates="pipeline")
    anomalies = relationship("Anomaly", back_populates="pipeline")
    alerts = relationship("MaintenanceAlert", back_populates="pipeline")


class SensorData(Base):
    """Raw sensor data uploaded by users"""
    __tablename__ = 'sensor_data'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    upload_id = Column(Integer, ForeignKey('file_uploads.id'), nullable=False)
    
    transaction_time = Column(DateTime, nullable=False, index=True)
    value = Column(Float, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ProcessedData(Base):
    """Preprocessed and engineered data"""
    __tablename__ = 'processed_data'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    upload_id = Column(Integer, ForeignKey('file_uploads.id'), nullable=False)
    
    transaction_time = Column(DateTime, nullable=False, index=True)
    original_value = Column(Float, nullable=False)
    features = Column(JSON)  # Store engineered features as JSON
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ModelMetrics(Base):
    """Model training and evaluation metrics"""
    __tablename__ = 'model_metrics'
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, ForeignKey('pipeline_executions.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # Performance metrics
    rmse = Column(Float)
    mae = Column(Float)
    r2_score = Column(Float)
    mape = Column(Float)
    smape = Column(Float)
    mse = Column(Float)
    
    # Training info
    epochs_trained = Column(Integer)
    batch_size = Column(Integer)
    training_time = Column(Float)  # in seconds
    
    # Model architecture
    model_architecture = Column(JSON)
    hyperparameters = Column(JSON)
    
    # Model file path
    model_path = Column(String(500))
    scaler_path = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    pipeline = relationship("PipelineExecution", back_populates="model_metrics")


class Prediction(Base):
    """Forecasted predictions"""
    __tablename__ = 'predictions'
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, ForeignKey('pipeline_executions.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    timestamp = Column(DateTime, nullable=False, index=True)
    predicted_value = Column(Float, nullable=False)
    actual_value = Column(Float)  # Null for future predictions
    lower_bound = Column(Float)
    upper_bound = Column(Float)
    confidence_interval_width = Column(Float)
    
    is_future_prediction = Column(Boolean, default=False)
    prediction_horizon = Column(Integer)  # Steps ahead
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    pipeline = relationship("PipelineExecution", back_populates="predictions")


class Anomaly(Base):
    """Detected anomalies"""
    __tablename__ = 'anomalies'
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, ForeignKey('pipeline_executions.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    timestamp = Column(DateTime, nullable=False, index=True)
    value = Column(Float, nullable=False)
    anomaly_score = Column(Float, nullable=False)
    anomaly_type = Column(String(50))  # 'prediction', 'residual', 'combined'
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    pipeline = relationship("PipelineExecution", back_populates="anomalies")


class MaintenanceAlert(Base):
    """Maintenance alerts generated"""
    __tablename__ = 'maintenance_alerts'
    
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, ForeignKey('pipeline_executions.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    timestamp = Column(DateTime, nullable=False, index=True)
    alert_type = Column(String(50), nullable=False)  # 'HIGH_VALUE', 'ANOMALY', 'RAPID_CHANGE'
    severity = Column(String(20), nullable=False)  # 'HIGH', 'MEDIUM', 'LOW'
    message = Column(Text, nullable=False)
    
    predicted_value = Column(Float)
    threshold = Column(Float)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    pipeline = relationship("PipelineExecution", back_populates="alerts")


# Database connection and session management
class Database:
    """Database connection manager"""
    
    def __init__(self, database_url: str):
        """
        Initialize database connection
        
        Args:
            database_url: PostgreSQL connection string
        """
        self.engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20
        )
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
    
    def create_all_tables(self):
        """Create all tables in the database"""
        Base.metadata.create_all(bind=self.engine)
    
    def drop_all_tables(self):
        """Drop all tables (use with caution!)"""
        Base.metadata.drop_all(bind=self.engine)
    
    def get_session(self):
        """Get database session"""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()


# Utility functions
def create_user_schema(engine, username: str):
    """
    Create a schema for a specific user
    
    Args:
        engine: SQLAlchemy engine
        username: Username for schema name
    """
    schema_name = f"user_{username}"
    with engine.connect() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema_name}")
        conn.commit()
    return schema_name


def get_database_url(
    host: str = "localhost",
    port: int = 5432,
    database: str = "hvac_maintenance",
    user: str = "postgres",
    password: str = "postgres"
) -> str:
    """
    Construct PostgreSQL database URL
    
    Args:
        host: Database host
        port: Database port
        database: Database name
        user: Database user
        password: Database password
        
    Returns:
        Database URL string
    """
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"
