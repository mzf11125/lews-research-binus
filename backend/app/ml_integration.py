"""
ML Integration Module
Bridges the backend with the ML model for risk prediction
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from geoalchemy2.functions import ST_DWithin, ST_Distance
from typing import Dict, Any
import numpy as np
from datetime import datetime, timedelta


async def calculate_risk_score(
    db: Session,
    latitude: float,
    longitude: float,
    radius_m: float = 500
) -> Dict[str, Any]:
    """
    Calculate landslide risk score for a location using:
    1. Nearby IoT sensor readings
    2. InSAR displacement data
    3. Historical event patterns

    Returns a risk assessment with score (0-1) and contributing factors.
    """

    # Create point for the query location
    point_wkt = f'POINT({longitude} {latitude})'

    # Get nearby sensors
    nearby_sensors = db.query(func.count(Sensor.id)).filter(
        ST_DWithin(Sensor.location, point_wkt, radius_m)
    ).scalar()

    from app.models import Sensor, Measurement, InSARPixel

    # Get recent sensor data in the area
    recent_time = datetime.utcnow() - timedelta(hours=24)

    # Collect sensor readings
    sensor_readings = []
    sensors = db.query(Sensor).filter(
        ST_DWithin(Sensor.location, point_wkt, radius_m * 2)  # Larger radius for context
    ).all()

    pore_pressures = []
    displacements = []
    rainfall_values = []

    for sensor in sensors:
        latest = db.query(Measurement).filter(
            Measurement.sensor_id == sensor.sensor_id
        ).order_by(Measurement.timestamp.desc()).first()

        if latest:
            if latest.pore_pressure:
                pore_pressures.append(latest.pore_pressure)
            if latest.displacement:
                displacements.append(latest.displacement)
            if latest.rainfall:
                rainfall_values.append(latest.rainfall)

    # Get InSAR data for the area
    insar_pixels = db.query(InSARPixel).filter(
        ST_DWithin(InSARPixel.location, point_wkt, radius_m * 3)
    ).filter(InSARPixel.coherence > 0.4).all()

    velocities = [p.velocity for p in insar_pixels if p.velocity is not None]

    # Calculate risk factors
    risk_factors = {
        "pore_pressure_risk": 0,
        "displacement_risk": 0,
        "rainfall_risk": 0,
        "insar_velocity_risk": 0,
        "slope_risk": 0  # Placeholder for slope data
    }

    # Pore pressure risk (high pore pressure = high risk)
    if pore_pressures:
        avg_pore_pressure = np.mean(pore_pressures)
        if avg_pore_pressure > 150:
            risk_factors["pore_pressure_risk"] = 0.9
        elif avg_pore_pressure > 100:
            risk_factors["pore_pressure_risk"] = 0.6
        elif avg_pore_pressure > 50:
            risk_factors["pore_pressure_risk"] = 0.3

    # Displacement risk
    if displacements:
        max_displacement = max(abs(d) for d in displacements)
        if max_displacement > 20:
            risk_factors["displacement_risk"] = 0.9
        elif max_displacement > 10:
            risk_factors["displacement_risk"] = 0.6
        elif max_displacement > 5:
            risk_factors["displacement_risk"] = 0.3

    # Rainfall risk (24h accumulation)
    if rainfall_values:
        total_rainfall = sum(rainfall_values)
        if total_rainfall > 150:
            risk_factors["rainfall_risk"] = 0.95
        elif total_rainfall > 100:
            risk_factors["rainfall_risk"] = 0.7
        elif total_rainfall > 50:
            risk_factors["rainfall_risk"] = 0.4

    # InSAR velocity risk (negative = subsidence)
    if velocities:
        avg_velocity = np.mean(velocities)
        if avg_velocity < -50:
            risk_factors["insar_velocity_risk"] = 0.9
        elif avg_velocity < -30:
            risk_factors["insar_velocity_risk"] = 0.7
        elif avg_velocity < -15:
            risk_factors["insar_velocity_risk"] = 0.4

    # Calculate overall risk score (weighted average)
    weights = {
        "pore_pressure_risk": 0.25,
        "displacement_risk": 0.30,
        "rainfall_risk": 0.25,
        "insar_velocity_risk": 0.20
    }

    overall_risk = sum(
        risk_factors[factor] * weights[factor]
        for factor in weights.keys()
    )

    # Determine risk level
    if overall_risk >= 0.7:
        risk_level = "critical"
        alert_level = "warning"
    elif overall_risk >= 0.5:
        risk_level = "high"
        alert_level = "watch"
    elif overall_risk >= 0.3:
        risk_level = "medium"
        alert_level = "advisory"
    else:
        risk_level = "low"
        alert_level = "advisory"

    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "risk_score": round(overall_risk, 3),
        "risk_level": risk_level,
        "alert_level": alert_level,
        "risk_factors": risk_factors,
        "data_summary": {
            "nearby_sensors": len(sensors),
            "insar_pixels": len(insar_pixels),
            "avg_pore_pressure": round(np.mean(pore_pressures), 2) if pore_pressures else None,
            "max_displacement": round(max(abs(d) for d in displacements), 2) if displacements else None,
            "total_rainfall": round(sum(rainfall_values), 2) if rainfall_values else None,
            "avg_velocity": round(np.mean(velocities), 2) if velocities else None
        },
        "timestamp": datetime.utcnow().isoformat()
    }


def get_ml_prediction(features: Dict[str, Any]) -> float:
    """
    Get prediction from the ML model.

    This is a placeholder function that would load and use
    the trained model from ml_models directory.
    """
    # TODO: Load actual model from ml_models/predictor.py
    # For now, use a simple heuristic

    risk = 0.0

    if "pore_pressure" in features and features["pore_pressure"]:
        risk += min(features["pore_pressure"] / 200, 0.3)

    if "displacement" in features and features["displacement"]:
        risk += min(abs(features["displacement"]) / 50, 0.3)

    if "rainfall" in features and features["rainfall"]:
        risk += min(features["rainfall"] / 200, 0.25)

    if "velocity" in features and features["velocity"]:
        risk += min(abs(features["velocity"]) / 100, 0.15)

    return round(min(risk, 1.0), 3)
