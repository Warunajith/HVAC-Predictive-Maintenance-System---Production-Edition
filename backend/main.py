"""
FastAPI Backend for HVAC Predictive Maintenance System
Handles user authentication, file uploads, and pipeline orchestration
"""
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, BackgroundTasks, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import pandas as pd
import numpy as np
import os
import shutil
import logging
from pathlib import Path

from database import (
    Database, User, FileUpload, PipelineExecution, 
    SensorData, ProcessedData, ModelMetrics, Prediction,
    Anomaly, MaintenanceAlert, PipelineStatus, get_database_url
)

# Import existing pipeline components
import sys
sys.path.append('/home/claude')
from config import Config
from data_pipeline import DataPipeline
from training_pipeline import TrainingPipeline
from forecasting_pipeline import ForecastingPipeline
from utils import setup_logging, set_random_seeds, configure_gpu

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Database setup
DATABASE_URL = get_database_url(
    host=os.getenv("DB_HOST", "postgres"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME", "hvac_maintenance"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "postgres")
)

db_manager = Database(DATABASE_URL)

# Upload directory
UPLOAD_DIR = Path("/app/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Models directory
MODELS_DIR = Path("/app/models")
MODELS_DIR.mkdir(exist_ok=True)

# Initialize FastAPI app
app = FastAPI(
    title="HVAC Predictive Maintenance API",
    description="Production API for HVAC sensor data analysis and predictive maintenance",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Pydantic Models for Request/Response
# ============================================================================

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class LoginRequest(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class FileUploadResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_size: int
    row_count: int
    upload_time: datetime
    message: str


class PipelineStatusResponse(BaseModel):
    id: int
    status: str
    current_stage: Optional[str]
    progress_percentage: float
    data_pipeline_completed: bool
    training_pipeline_completed: bool
    forecasting_pipeline_completed: bool
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    
    class Config:
        from_attributes = True


class ModelMetricsResponse(BaseModel):
    rmse: float
    mae: float
    r2_score: float
    mape: float
    smape: float
    epochs_trained: int
    training_time: float
    
    class Config:
        from_attributes = True


class PredictionResponse(BaseModel):
    timestamp: datetime
    predicted_value: float
    actual_value: Optional[float]
    lower_bound: float
    upper_bound: float
    is_future_prediction: bool
    
    class Config:
        from_attributes = True


class AnomalyResponse(BaseModel):
    timestamp: datetime
    value: float
    anomaly_score: float
    anomaly_type: str
    
    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    timestamp: datetime
    alert_type: str
    severity: str
    message: str
    predicted_value: Optional[float]
    
    class Config:
        from_attributes = True


# ============================================================================
# Authentication and Security
# ============================================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_db():
    """Get database session"""
    db = db_manager.SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.username == token_data.username).first()
    if user is None:
        raise credentials_exception
    return user


# ============================================================================
# API Endpoints
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    logger.info("Creating database tables...")
    db_manager.create_all_tables()
    logger.info("Database initialized successfully")


@app.get("/")
def read_root():
    """Root endpoint"""
    return {
        "message": "HVAC Predictive Maintenance API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


# ============================================================================
# User Authentication Endpoints
# ============================================================================

@app.post("/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user already exists
    db_user = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    
    if db_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user.password)
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        full_name=user.full_name
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    logger.info(f"New user registered: {user.username}")
    
    return new_user


@app.post("/token", response_model=Token)
def login(
    form_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """User login - returns JWT token"""
    user = db.query(User).filter(User.username == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    logger.info(f"User logged in: {user.username}")
    
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user info"""
    return current_user


# ============================================================================
# File Upload Endpoint
# ============================================================================

@app.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload CSV file with sensor data
    Validates file and stores in database
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed"
        )
    
    # Create user-specific directory
    user_dir = UPLOAD_DIR / str(current_user.id)
    user_dir.mkdir(exist_ok=True)
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = user_dir / filename
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Read and validate CSV
        df = pd.read_csv(file_path)
        
        if 'TransactionTime' not in df.columns or 'Value' not in df.columns:
            os.remove(file_path)
            raise HTTPException(
                status_code=400,
                detail="CSV must contain 'TransactionTime' and 'Value' columns"
            )
        
        row_count = len(df)
        file_size = os.path.getsize(file_path)
        
        # Create file upload record
        file_upload = FileUpload(
            user_id=current_user.id,
            filename=filename,
            original_filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            row_count=row_count
        )
        db.add(file_upload)
        db.commit()
        db.refresh(file_upload)
        
        # Save sensor data to database
        df['TransactionTime'] = pd.to_datetime(df['TransactionTime'])
        for _, row in df.iterrows():
            sensor_data = SensorData(
                user_id=current_user.id,
                upload_id=file_upload.id,
                transaction_time=row['TransactionTime'],
                value=row['Value']
            )
            db.add(sensor_data)
        
        db.commit()
        
        logger.info(f"File uploaded successfully: {filename} by user {current_user.username}")
        
        return FileUploadResponse(
            id=file_upload.id,
            filename=filename,
            original_filename=file.filename,
            file_size=file_size,
            row_count=row_count,
            upload_time=file_upload.upload_time,
            message="File uploaded successfully. You can now start the pipeline execution."
        )
        
    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="CSV file is empty")
    except Exception as e:
        logger.error(f"File upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")


# ============================================================================
# Pipeline Execution Endpoints
# ============================================================================

def run_complete_pipeline(
    upload_id: int,
    user_id: int,
    pipeline_id: int,
    db_session: Session
):
    """
    Background task to run complete pipeline
    """
    logger.info(f"Starting pipeline execution for upload_id: {upload_id}")
    
    try:
        # Update pipeline status
        pipeline = db_session.query(PipelineExecution).filter(
            PipelineExecution.id == pipeline_id
        ).first()
        
        pipeline.status = PipelineStatus.RUNNING
        pipeline.started_at = datetime.utcnow()
        pipeline.current_stage = "data_preprocessing"
        pipeline.progress_percentage = 0
        db_session.commit()
        
        # Get file upload info
        file_upload = db_session.query(FileUpload).filter(
            FileUpload.id == upload_id
        ).first()
        
        # Initialize config
        config = Config()
        config.data_dir = str(UPLOAD_DIR / str(user_id))
        config.model_dir = str(MODELS_DIR / str(user_id))
        os.makedirs(config.model_dir, exist_ok=True)
        
        setup_logging(config.log_dir, "INFO")
        set_random_seeds(config.random_seed)
        configure_gpu(config.use_gpu)
        
        # ===== STAGE 1: Data Pipeline =====
        logger.info("Running data pipeline...")
        pipeline.current_stage = "data_preprocessing"
        pipeline.progress_percentage = 10
        db_session.commit()
        
        data_pipeline = DataPipeline(config)
        data_splits = data_pipeline.run_pipeline(
            data_source='csv',
            source_path=file_upload.file_path
        )
        
        # Save processed data
        processed_df = pd.read_csv(os.path.join(config.data_dir, 'processed_data.csv'))
        for _, row in processed_df.iterrows():
            processed_data = ProcessedData(
                user_id=user_id,
                upload_id=upload_id,
                transaction_time=pd.to_datetime(row['TransactionTime']),
                original_value=row['Value'],
                features={col: row[col] for col in processed_df.columns 
                         if col not in ['TransactionTime', 'Value']}
            )
            db_session.add(processed_data)
        
        db_session.commit()
        
        pipeline.data_pipeline_completed = True
        pipeline.progress_percentage = 40
        db_session.commit()
        
        # ===== STAGE 2: Training Pipeline =====
        logger.info("Running training pipeline...")
        pipeline.current_stage = "training"
        db_session.commit()
        
        training_pipeline = TrainingPipeline(config)

        start_time = datetime.utcnow()

        model, metrics = training_pipeline.run_full_training_pipeline(
            data_splits=data_splits,
            tune_hyperparameters=False,  # Set to True for production with more time
            use_bidirectional=False
        )
        
        end_time = datetime.utcnow()

        training_time = (end_time - start_time).total_seconds()

        # Save model metrics
        model_path = os.path.join(config.model_dir, f"model_{pipeline_id}.h5")
        scaler_path = os.path.join(config.model_dir, f"scaler_{pipeline_id}.pkl")
        
        model.save_model(model_path)
        data_pipeline.save_scaler(scaler_path)
        
        model_metrics = ModelMetrics(
            pipeline_id=pipeline_id,
            user_id=user_id,
            rmse=metrics['RMSE'],
            mae=metrics['MAE'],
            r2_score=metrics['R2'],
            mape=metrics['MAPE'],
            smape=metrics['SMAPE'],
            mse=metrics['MSE'],
            epochs_trained=config.model.epochs,
            batch_size=config.model.batch_size,
            training_time=training_time,
            model_path=model_path,
            scaler_path=scaler_path,
            model_architecture={"lstm_units": config.model.lstm_units},
            hyperparameters=config.model.__dict__
        )
        db_session.add(model_metrics)
        db_session.commit()
        
        pipeline.training_pipeline_completed = True
        pipeline.progress_percentage = 70
        db_session.commit()
        
        # ===== STAGE 3: Forecasting Pipeline =====
        logger.info("Running forecasting pipeline...")
        pipeline.current_stage = "forecasting"
        db_session.commit()
        
        forecasting_pipeline = ForecastingPipeline(config)
        forecasting_pipeline.load_model(model_path)
        forecasting_pipeline.load_data_pipeline(
            scaler_path,
            os.path.join(config.model_dir, 'feature_columns.txt')
        )
        
        results = forecasting_pipeline.run_forecasting_pipeline(
            data_source='csv',
            source_path=file_upload.file_path
        )
        
        # Save predictions
        predictions_df = results['predictions']
        predictions_df['actual_value'] = results['actual_values']

        for _, row in predictions_df.iterrows():
            prediction = Prediction(
                pipeline_id=pipeline_id,
                user_id=user_id,
                timestamp=row['timestamp'],
                predicted_value=row['prediction'],
                actual_value=row['actual_value'],
                lower_bound=row['lower_bound'],
                upper_bound=row['upper_bound'],
                confidence_interval_width=row['confidence_interval_width'],
                is_future_prediction=False
            )
            db_session.add(prediction)
        
        # Generate future predictions (100 steps)
        last_sequence_idx = len(data_splits['X_test']) - 1
        if last_sequence_idx >= 0:
            last_sequence = data_splits['X_test'][last_sequence_idx]
            future_forecasts = forecasting_pipeline.forecast_future(
                last_sequence, n_steps=100
            )
            
            last_timestamp = predictions_df['timestamp'].max()
            for i, row in future_forecasts.iterrows():
                future_timestamp = last_timestamp + pd.Timedelta(hours=row['forecast_horizon'])
                prediction = Prediction(
                    pipeline_id=pipeline_id,
                    user_id=user_id,
                    timestamp=future_timestamp,
                    predicted_value=row['forecast'],
                    is_future_prediction=True,
                    prediction_horizon=row['forecast_horizon'],
                    lower_bound=row['forecast'] * 0.95,  # Simplified
                    upper_bound=row['forecast'] * 1.05
                )
                db_session.add(prediction)
        
        # Save anomalies
        if 'is_anomaly' in predictions_df.columns:
            anomalies_df = predictions_df[predictions_df['is_anomaly'] == True]
            for _, row in anomalies_df.iterrows():
                anomaly = Anomaly(
                    pipeline_id=pipeline_id,
                    user_id=user_id,
                    timestamp=row['timestamp'],
                    value=row['prediction'],
                    anomaly_score=row['anomaly_score'],
                    anomaly_type='prediction'
                )
                db_session.add(anomaly)
        
        # Save maintenance alerts
        for alert in results.get('alerts', []):
            maintenance_alert = MaintenanceAlert(
                pipeline_id=pipeline_id,
                user_id=user_id,
                timestamp=alert['timestamp'],
                alert_type=alert['type'],
                severity=alert['severity'],
                message=alert['message'],
                predicted_value=alert.get('predicted_value')
            )
            db_session.add(maintenance_alert)
        
        db_session.commit()
        
        # Update pipeline as completed
        pipeline.forecasting_pipeline_completed = True
        pipeline.status = PipelineStatus.COMPLETED
        pipeline.current_stage = "completed"
        pipeline.progress_percentage = 100
        pipeline.completed_at = datetime.utcnow()
        db_session.commit()
        
        logger.info(f"Pipeline execution completed for upload_id: {upload_id}")
        
    except Exception as e:
        logger.error(f"Pipeline execution failed: {str(e)}")
        pipeline.status = PipelineStatus.FAILED
        pipeline.error_message = str(e)
        db_session.commit()
        raise


@app.post("/pipeline/start/{upload_id}", response_model=PipelineStatusResponse)
async def start_pipeline(
    upload_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Start pipeline execution for uploaded file
    """
    # Verify file upload exists and belongs to user
    file_upload = db.query(FileUpload).filter(
        FileUpload.id == upload_id,
        FileUpload.user_id == current_user.id
    ).first()
    
    if not file_upload:
        raise HTTPException(status_code=404, detail="File upload not found")
    
    # Check if pipeline already exists
    existing_pipeline = db.query(PipelineExecution).filter(
        PipelineExecution.upload_id == upload_id
    ).first()
    
    if existing_pipeline and existing_pipeline.status == PipelineStatus.RUNNING:
        raise HTTPException(
            status_code=400,
            detail="Pipeline is already running for this file"
        )
    
    # Create new pipeline execution
    pipeline = PipelineExecution(
        user_id=current_user.id,
        upload_id=upload_id,
        status=PipelineStatus.PENDING
    )
    db.add(pipeline)
    db.commit()
    db.refresh(pipeline)
    
    # Start pipeline in background
    background_tasks.add_task(
        run_complete_pipeline,
        upload_id,
        current_user.id,
        pipeline.id,
        db
    )
    
    logger.info(f"Pipeline started for upload_id: {upload_id}")
    
    return pipeline


@app.get("/pipeline/status/{pipeline_id}", response_model=PipelineStatusResponse)
def get_pipeline_status(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get pipeline execution status"""
    pipeline = db.query(PipelineExecution).filter(
        PipelineExecution.id == pipeline_id,
        PipelineExecution.user_id == current_user.id
    ).first()
    
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    
    return pipeline


@app.get("/pipeline/list", response_model=List[PipelineStatusResponse])
def list_pipelines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all pipeline executions for current user"""
    pipelines = db.query(PipelineExecution).filter(
        PipelineExecution.user_id == current_user.id
    ).order_by(PipelineExecution.started_at.desc()).all()
    
    return pipelines


# ============================================================================
# Results Endpoints
# ============================================================================

@app.get("/results/metrics/{pipeline_id}", response_model=ModelMetricsResponse)
def get_model_metrics(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get model performance metrics"""
    metrics = db.query(ModelMetrics).filter(
        ModelMetrics.pipeline_id == pipeline_id,
        ModelMetrics.user_id == current_user.id
    ).first()
    
    if not metrics:
        raise HTTPException(status_code=404, detail="Metrics not found")
    
    return metrics


@app.get("/results/predictions/{pipeline_id}", response_model=List[PredictionResponse])
def get_predictions(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 10000
):
    """Get all predictions including future forecasts"""
    predictions = db.query(Prediction).filter(
        Prediction.pipeline_id == pipeline_id,
        Prediction.user_id == current_user.id
    ).order_by(Prediction.timestamp).limit(limit).all()
    
    return predictions


@app.get("/results/anomalies/{pipeline_id}", response_model=List[AnomalyResponse])
def get_anomalies(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detected anomalies"""
    anomalies = db.query(Anomaly).filter(
        Anomaly.pipeline_id == pipeline_id,
        Anomaly.user_id == current_user.id
    ).order_by(Anomaly.timestamp).all()
    
    return anomalies


@app.get("/results/alerts/{pipeline_id}", response_model=List[AlertResponse])
def get_alerts(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get maintenance alerts"""
    alerts = db.query(MaintenanceAlert).filter(
        MaintenanceAlert.pipeline_id == pipeline_id,
        MaintenanceAlert.user_id == current_user.id
    ).order_by(MaintenanceAlert.timestamp.desc()).all()
    
    return alerts


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
