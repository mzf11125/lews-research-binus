"""
Configuration for ML Training and Inference
"""

import os

# Database connection
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://lews_user:lews_password@localhost:5432/lews_db"
)

# Model paths
MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_MODEL_PATH = os.path.join(MODEL_DIR, "saved_models", "risk_predictor.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "saved_models", "scaler.pkl")

# Feature columns for the model
FEATURE_COLUMNS = [
    "pore_pressure",      # kPa
    "displacement",       # mm
    "rainfall_24h",       # mm
    "soil_moisture",      # %
    "insar_velocity",     # mm/year
    "insar_coherence",    # 0-1
    "elevation",          # meters
    "slope_angle",        # degrees
    "temperature",        # Celsius
]

# Risk thresholds
RISK_THRESHOLDS = {
    "low": 0.3,
    "medium": 0.5,
    "high": 0.7,
    "critical": 0.85
}
