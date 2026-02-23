"""
Streamlit Frontend for HVAC Predictive Maintenance System
User interface for file upload, pipeline monitoring, and results visualization
"""
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import time
import os
from typing import Optional, Dict, Any

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://backend:8000")

# Page configuration
st.set_page_config(
    page_title="HVAC Predictive Maintenance",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================================
# Session State Management
# ============================================================================

def init_session_state():
    """Initialize session state variables"""
    if 'token' not in st.session_state:
        st.session_state.token = None
    if 'username' not in st.session_state:
        st.session_state.username = None
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 'login'
    if 'pipeline_id' not in st.session_state:
        st.session_state.pipeline_id = None


def logout():
    """Clear session and logout"""
    st.session_state.token = None
    st.session_state.username = None
    st.session_state.user_id = None
    st.session_state.pipeline_id = None
    st.session_state.current_page = 'login'


# ============================================================================
# API Helper Functions
# ============================================================================

def api_request(
    endpoint: str,
    method: str = "GET",
    data: Optional[Dict] = None,
    files: Optional[Dict] = None,
    token: Optional[str] = None
) -> Optional[Dict]:
    """
    Make API request
    
    Args:
        endpoint: API endpoint
        method: HTTP method
        data: Request data
        files: Files to upload
        token: Authorization token
        
    Returns:
        Response JSON or None
    """
    url = f"{API_BASE_URL}{endpoint}"
    headers = {}
    
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            if files:
                response = requests.post(url, files=files, headers=headers)
            else:
                headers["Content-Type"] = "application/json"
                response = requests.post(url, json=data, headers=headers)
        elif method == "PUT":
            response = requests.put(url, json=data, headers=headers)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        else:
            return None
        
        if response.status_code in [200, 201]:
            return response.json()
        elif response.status_code == 401:
            st.error("Authentication failed. Please login again.")
            logout()
            return None
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        st.error(f"Request failed: {str(e)}")
        return None


# ============================================================================
# Login/Registration Page
# ============================================================================

def login_page():
    """Login and registration page"""
    st.markdown('<div class="main-header">🏭 HVAC Predictive Maintenance System</div>', 
                unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login to Your Account")
        
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
            
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    # Login request
                    response = api_request(
                        "/token",
                        method="POST",
                        data={
                            "username": username,
                            "password": password
                        }

                    )
                    
                    if response and "access_token" in response:
                        st.session_state.token = response["access_token"]
                        st.session_state.username = username
                        
                        # Get user info
                        user_info = api_request(
                            "/users/me",
                            token=st.session_state.token
                        )
                        
                        if user_info:
                            st.session_state.user_id = user_info["id"]
                            st.session_state.current_page = 'upload'
                            st.success("Login successful!")
                            st.rerun()
    
    with tab2:
        st.subheader("Create New Account")
        
        with st.form("register_form"):
            new_username = st.text_input("Username", key="reg_username")
            new_email = st.text_input("Email", key="reg_email")
            new_full_name = st.text_input("Full Name (Optional)", key="reg_fullname")
            new_password = st.text_input("Password", type="password", key="reg_password")
            confirm_password = st.text_input("Confirm Password", type="password", key="reg_confirm")
            register = st.form_submit_button("Register")
            
            if register:
                if not new_username or not new_email or not new_password:
                    st.error("Please fill in all required fields")
                elif new_password != confirm_password:
                    st.error("Passwords do not match")
                elif len(new_password) < 6:
                    st.error("Password must be at least 6 characters")
                else:
                    # Register request
                    response = api_request(
                        "/register",
                        method="POST",
                        data={
                            "username": new_username,
                            "email": new_email,
                            "password": new_password,
                            "full_name": new_full_name if new_full_name else None
                        }
                    )
                    
                    if response:
                        st.success("Registration successful! Please login.")


# ============================================================================
# File Upload Page
# ============================================================================

def upload_page():
    """File upload and pipeline initiation page"""
    st.markdown('<div class="main-header">📤 Upload Sensor Data</div>', 
                unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.write(f"Welcome, **{st.session_state.username}**!")
    with col2:
        if st.button("Logout"):
            logout()
            st.rerun()
    
    st.markdown("---")
    
    # Instructions
    with st.expander("📋 Instructions", expanded=True):
        st.markdown("""
        **How to use this system:**
        
        1. **Prepare your CSV file** with the following columns:
           - `TransactionTime`: Timestamp of the sensor reading (YYYY-MM-DD HH:MM:SS)
           - `Value`: Sensor value (temperature, pressure, etc.)
        
        2. **Upload the file** using the file uploader below
        
        3. **Start the pipeline** to begin analysis
        
        4. **Monitor progress** and view results once complete
        
        **Note**: Processing time depends on data size (typically 2-10 minutes)
        """)
    
    st.markdown("---")
    
    # File Upload Section
    st.subheader("Upload Your Data")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="Upload a CSV file with TransactionTime and Value columns"
    )
    
    if uploaded_file is not None:
        # Display file info
        st.info(f"📁 File: {uploaded_file.name} ({uploaded_file.size / 1024:.2f} KB)")
        
        # Preview data
        try:
            df_preview = pd.read_csv(uploaded_file)
            uploaded_file.seek(0)  # Reset file pointer
            
            st.write("**Data Preview:**")
            st.dataframe(df_preview.head(10), use_container_width=True)
            
            # Validate columns
            if 'TransactionTime' not in df_preview.columns or 'Value' not in df_preview.columns:
                st.error("❌ CSV must contain 'TransactionTime' and 'Value' columns")
            else:
                st.success("✅ File format is valid")
                
                # Upload button
                if st.button("🚀 Upload and Start Pipeline", type="primary"):
                    with st.spinner("Uploading file..."):
                        # Upload file
                        files = {"file": (uploaded_file.name, uploaded_file, "text/csv")}
                        response = api_request(
                            "/upload",
                            method="POST",
                            files=files,
                            token=st.session_state.token
                        )
                        
                        if response:
                            st.success(response["message"])
                            upload_id = response["id"]
                            
                            # Start pipeline
                            with st.spinner("Starting pipeline..."):
                                pipeline_response = api_request(
                                    f"/pipeline/start/{upload_id}",
                                    method="POST",
                                    token=st.session_state.token
                                )
                                
                                if pipeline_response:
                                    st.session_state.pipeline_id = pipeline_response["id"]
                                    st.success("Pipeline started successfully!")
                                    time.sleep(2)
                                    st.session_state.current_page = 'monitor'
                                    st.rerun()
        
        except Exception as e:
            st.error(f"Error reading file: {str(e)}")
    
    # Show recent uploads
    st.markdown("---")
    st.subheader("Recent Pipelines")
    
    pipelines = api_request("/pipeline/list", token=st.session_state.token)
    
    if pipelines:
        for pipeline in pipelines[:5]:  # Show last 5
            status_color = {
                'pending': '🟡',
                'running': '🔵',
                'completed': '🟢',
                'failed': '🔴'
            }.get(pipeline['status'], '⚪')
            
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.write(f"{status_color} Pipeline #{pipeline['id']}")
            with col2:
                if pipeline['started_at']:
                    started = datetime.fromisoformat(pipeline['started_at'].replace('Z', '+00:00'))
                    st.write(f"Started: {started.strftime('%Y-%m-%d %H:%M')}")
            with col3:
                if st.button("View", key=f"view_{pipeline['id']}"):
                    st.session_state.pipeline_id = pipeline['id']
                    if pipeline['status'] == 'completed':
                        st.session_state.current_page = 'results'
                    else:
                        st.session_state.current_page = 'monitor'
                    st.rerun()


# ============================================================================
# Pipeline Monitoring Page
# ============================================================================

def monitor_page():
    """Monitor pipeline execution progress"""
    st.markdown('<div class="main-header">⚙️ Pipeline Execution</div>', 
                unsafe_allow_html=True)
    
    if st.button("← Back to Upload"):
        st.session_state.current_page = 'upload'
        st.rerun()
    
    st.markdown("---")
    
    if not st.session_state.pipeline_id:
        st.warning("No pipeline selected")
        return
    
    # Auto-refresh placeholder
    placeholder = st.empty()
    
    # Poll for status
    max_iterations = 600  # 10 minutes max
    iteration = 0
    
    while iteration < max_iterations:
        # Get pipeline status
        status = api_request(
            f"/pipeline/status/{st.session_state.pipeline_id}",
            token=st.session_state.token
        )
        
        if not status:
            st.error("Failed to get pipeline status")
            break
        
        with placeholder.container():
            # Status header
            status_emoji = {
                'pending': '⏳',
                'running': '▶️',
                'completed': '✅',
                'failed': '❌'
            }.get(status['status'], '❓')
            
            st.subheader(f"{status_emoji} Status: {status['status'].upper()}")
            
            # Progress bar
            progress = status['progress_percentage'] / 100.0
            st.progress(progress)
            st.write(f"**Progress:** {status['progress_percentage']:.1f}%")
            
            # Current stage
            if status['current_stage']:
                stage_display = {
                    'data_preprocessing': '📊 Data Preprocessing',
                    'training': '🧠 Model Training',
                    'forecasting': '🔮 Forecasting',
                    'completed': '✅ Completed'
                }.get(status['current_stage'], status['current_stage'])
                
                st.info(f"**Current Stage:** {stage_display}")
            
            # Stage completion
            col1, col2, col3 = st.columns(3)
            with col1:
                if status['data_pipeline_completed']:
                    st.success("✅ Data Pipeline")
                else:
                    st.info("⏳ Data Pipeline")
            with col2:
                if status['training_pipeline_completed']:
                    st.success("✅ Training")
                else:
                    st.info("⏳ Training")
            with col3:
                if status['forecasting_pipeline_completed']:
                    st.success("✅ Forecasting")
                else:
                    st.info("⏳ Forecasting")
            
            # Timestamps
            if status['started_at']:
                started = datetime.fromisoformat(status['started_at'].replace('Z', '+00:00'))
                st.write(f"**Started:** {started.strftime('%Y-%m-%d %H:%M:%S')}")
            
            if status['completed_at']:
                completed = datetime.fromisoformat(status['completed_at'].replace('Z', '+00:00'))
                duration = completed - started
                st.write(f"**Completed:** {completed.strftime('%Y-%m-%d %H:%M:%S')}")
                st.write(f"**Duration:** {duration}")
            
            # Error message
            if status['error_message']:
                st.error(f"**Error:** {status['error_message']}")
            
            # Navigation
            if status['status'] == 'completed':
                st.success("🎉 Pipeline completed successfully!")
                if st.button("View Results →", type="primary"):
                    st.session_state.current_page = 'results'
                    st.rerun()
                break
            elif status['status'] == 'failed':
                st.error("Pipeline execution failed")
                break
            elif status['status'] == 'running':
                st.info("Pipeline is running... (auto-refreshing every 5 seconds)")
        
        # Wait before next poll
        time.sleep(5)
        iteration += 1
    
    if iteration >= max_iterations:
        st.warning("Maximum polling time reached. Please refresh manually.")


# ============================================================================
# Results Page
# ============================================================================

def results_page():
    """Display pipeline results and visualizations"""
    st.markdown('<div class="main-header">📊 Analysis Results</div>', 
                unsafe_allow_html=True)
    
    col1, col2 = st.columns([4, 1])
    with col1:
        if st.button("← Back to Upload"):
            st.session_state.current_page = 'upload'
            st.rerun()
    with col2:
        if st.button("Logout"):
            logout()
            st.rerun()
    
    st.markdown("---")
    
    if not st.session_state.pipeline_id:
        st.warning("No pipeline selected")
        return
    
    # Get results
    metrics = api_request(
        f"/results/metrics/{st.session_state.pipeline_id}",
        token=st.session_state.token
    )
    
    predictions = api_request(
        f"/results/predictions/{st.session_state.pipeline_id}",
        token=st.session_state.token
    )
    
    anomalies = api_request(
        f"/results/anomalies/{st.session_state.pipeline_id}",
        token=st.session_state.token
    )
    
    alerts = api_request(
        f"/results/alerts/{st.session_state.pipeline_id}",
        token=st.session_state.token
    )
    
    # Display Model Metrics
    st.header("🎯 Model Performance Metrics")
    
    if metrics:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("RMSE", f"{metrics['rmse']:.4f}")
            st.metric("MAE", f"{metrics['mae']:.4f}")
        with col2:
            st.metric("R² Score", f"{metrics['r2_score']:.4f}")
            st.metric("MAPE", f"{metrics['mape']:.2f}%")
        with col3:
            st.metric("SMAPE", f"{metrics['smape']:.2f}%")
            st.metric("Training Time", f"{metrics['training_time']:.1f}s")
    else:
        st.info("⏳ Models are still being trained")
    st.markdown("---")
    
    # Time Series Chart
    st.header("📈 Time Series Forecast")
    
    if predictions:
        df_pred = pd.DataFrame(predictions)
        df_pred['timestamp'] = pd.to_datetime(df_pred['timestamp'])
        
        # Separate actual and future predictions
        df_actual = df_pred[~df_pred['is_future_prediction']]
        df_future = df_pred[df_pred['is_future_prediction']]
        
        # Create interactive plot
        fig = go.Figure()
        
        # Actual values
        if 'actual_value' in df_actual.columns:
            fig.add_trace(go.Scatter(
                x=df_actual['timestamp'],
                y=df_actual['actual_value'],
                mode='lines',
                name='Actual',
                line=dict(color='blue', width=2)
            ))
        
        # Historical predictions
        fig.add_trace(go.Scatter(
            x=df_actual['timestamp'],
            y=df_actual['predicted_value'],
            mode='lines',
            name='Predicted (Historical)',
            line=dict(color='orange', width=2, dash='dot')
        ))
        
        # Future predictions
        fig.add_trace(go.Scatter(
            x=df_future['timestamp'],
            y=df_future['predicted_value'],
            mode='lines',
            name='Forecast (100 steps)',
            line=dict(color='red', width=2, dash='dash')
        ))
        
        # Confidence intervals for future
        if len(df_future) > 0:
            fig.add_trace(go.Scatter(
                x=df_future['timestamp'],
                y=df_future['upper_bound'],
                mode='lines',
                name='Upper Bound',
                line=dict(width=0),
                showlegend=False
            ))
            
            fig.add_trace(go.Scatter(
                x=df_future['timestamp'],
                y=df_future['lower_bound'],
                mode='lines',
                name='Confidence Interval',
                line=dict(width=0),
                fillcolor='rgba(255,0,0,0.2)',
                fill='tonexty'
            ))
        
        fig.update_layout(
            title="HVAC Sensor Data: Actual vs Predicted vs Future Forecast",
            xaxis_title="Time",
            yaxis_title="Sensor Value",
            height=600,
            hovermode='x unified',
            template='plotly_white'
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Summary statistics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Data Points", len(df_actual))
        with col2:
            st.metric("Future Predictions", len(df_future))
        with col3:
            avg_value = df_actual['predicted_value'].mean()
            st.metric("Average Value", f"{avg_value:.2f}")
    
    st.markdown("---")
    
    # Anomalies Section
    st.header("🚨 Detected Anomalies")
    
    if anomalies and len(anomalies) > 0:
        df_anomalies = pd.DataFrame(anomalies)
        df_anomalies['timestamp'] = pd.to_datetime(df_anomalies['timestamp'])
        
        st.warning(f"⚠️ {len(df_anomalies)} anomalies detected")
        
        # Anomaly chart
        fig_anomaly = px.scatter(
            df_anomalies,
            x='timestamp',
            y='value',
            color='anomaly_score',
            size='anomaly_score',
            title='Anomaly Detection',
            labels={'value': 'Sensor Value', 'timestamp': 'Time'},
            color_continuous_scale='Reds'
        )
        st.plotly_chart(fig_anomaly, use_container_width=True)
        
        # Anomaly table
        st.dataframe(
            df_anomalies[['timestamp', 'value', 'anomaly_score', 'anomaly_type']],
            use_container_width=True
        )
    else:
        st.success("✅ No anomalies detected")
    
    st.markdown("---")
    
    # Maintenance Alerts
    st.header("🔔 Maintenance Alerts")
    
    if alerts and len(alerts) > 0:
        df_alerts = pd.DataFrame(alerts)
        df_alerts['timestamp'] = pd.to_datetime(df_alerts['timestamp'])
        
        # Count by severity
        high_alerts = len(df_alerts[df_alerts['severity'] == 'HIGH'])
        medium_alerts = len(df_alerts[df_alerts['severity'] == 'MEDIUM'])
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Alerts", len(df_alerts))
        with col2:
            st.metric("High Severity", high_alerts, delta=None, 
                     delta_color="inverse" if high_alerts > 0 else "normal")
        with col3:
            st.metric("Medium Severity", medium_alerts)
        
        # Display alerts
        for _, alert in df_alerts.iterrows():
            severity_color = {
                'HIGH': 'error',
                'MEDIUM': 'warning',
                'LOW': 'info'
            }.get(alert['severity'], 'info')
            
            with st.container():
                if severity_color == 'error':
                    st.error(f"**{alert['alert_type']}** - {alert['message']}")
                elif severity_color == 'warning':
                    st.warning(f"**{alert['alert_type']}** - {alert['message']}")
                else:
                    st.info(f"**{alert['alert_type']}** - {alert['message']}")
                
                st.caption(f"Time: {alert['timestamp']}")
    else:
        st.success("✅ No maintenance alerts")
    
    st.markdown("---")
    
    # Download Results
    st.header("💾 Download Results")
    
    if predictions:
        df_download = pd.DataFrame(predictions)
        csv = df_download.to_csv(index=False)
        
        st.download_button(
            label="📥 Download Predictions CSV",
            data=csv,
            file_name=f"predictions_{st.session_state.pipeline_id}.csv",
            mime="text/csv"
        )


# ============================================================================
# Main Application
# ============================================================================

def main():
    """Main application entry point"""
    init_session_state()
    
    # Sidebar navigation
    with st.sidebar:
        # st.image("https://via.placeholder.com/150x50?text=HVAC+Maintenance", 
        #         use_column_width=True)
        # st.markdown("---")
        
        if st.session_state.token:
            st.success(f"Logged in as: **{st.session_state.username}**")
            st.markdown("---")
            
            # Navigation
            st.subheader("Navigation")
            
            if st.button("📤 Upload Data", use_container_width=True):
                st.session_state.current_page = 'upload'
                st.rerun()
            
            if st.session_state.pipeline_id:
                if st.button("⚙️ Monitor Pipeline", use_container_width=True):
                    st.session_state.current_page = 'monitor'
                    st.rerun()
                
                if st.button("📊 View Results", use_container_width=True):
                    st.session_state.current_page = 'results'
                    st.rerun()
            
            st.markdown("---")
            
            if st.button("🚪 Logout", use_container_width=True):
                logout()
                st.rerun()
        else:
            st.info("Please login to continue")
    
    # Route to appropriate page
    if not st.session_state.token:
        login_page()
    else:
        if st.session_state.current_page == 'upload':
            upload_page()
        elif st.session_state.current_page == 'monitor':
            monitor_page()
        elif st.session_state.current_page == 'results':
            results_page()
        else:
            upload_page()


if __name__ == "__main__":
    main()
