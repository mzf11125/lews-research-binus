"""
Dashboard Router - Endpoints for fetching visualization data
Provides aggregated data for the frontend dashboard
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Sensor, Measurement, InSARPixel, RiskAlert, LandslideEvent
from app.schemas import (
    DashboardStats, MapSensorData, InSARDataPoint,
    RiskAlertResponse, MeasurementResponse, DashboardData
)

router = APIRouter()


# ==================== Dashboard Statistics ====================

@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Get overall system statistics for the dashboard.
    """
    now = datetime.utcnow()
    yesterday = now - timedelta(hours=24)

    # Sensor counts
    total_sensors = db.query(func.count(Sensor.id)).scalar()
    active_sensors = db.query(func.count(Sensor.id)).filter(
        Sensor.status == "active"
    ).scalar()

    # Alert counts
    total_alerts = db.query(func.count(RiskAlert.id)).scalar()
    active_alerts = db.query(func.count(RiskAlert.id)).filter(
        and_(
            RiskAlert.status == "active",
            RiskAlert.expires_at > now
        )
    ).scalar()

    # Recent measurements
    total_measurements = db.query(func.count(Measurement.id)).filter(
        Measurement.timestamp >= yesterday
    ).scalar()

    # High risk areas (areas with high displacement or low coherence)
    high_risk_areas = db.query(func.count(InSARPixel.id)).filter(
        and_(
            InSARPixel.velocity < -30,  # More than 30mm/year subsidence
            InSARPixel.coherence > 0.4  # Reliable data
        )
    ).scalar()

    return DashboardStats(
        total_sensors=total_sensors or 0,
        active_sensors=active_sensors or 0,
        total_alerts=total_alerts or 0,
        active_alerts=active_alerts or 0,
        total_measurements_24h=total_measurements or 0,
        high_risk_areas=high_risk_areas or 0
    )


# ==================== Map Data ====================

@router.get("/dashboard/map/sensors", response_model=List[MapSensorData])
async def get_map_sensors(
    sensor_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get sensor locations and current status for map visualization.
    """
    query = db.query(Sensor)

    if sensor_type:
        query = query.filter(Sensor.sensor_type == sensor_type)

    sensors = query.all()

    result = []
    for sensor in sensors:
        # Get latest measurement value
        latest_measurement = db.query(Measurement).filter(
            Measurement.sensor_id == sensor.sensor_id
        ).order_by(Measurement.timestamp.desc()).first()

        latest_value = None
        risk_level = "normal"

        if latest_measurement:
            # Determine value and risk based on sensor type
            if sensor.sensor_type == "piezometer":
                latest_value = latest_measurement.pore_pressure
                if latest_value and latest_value > 150:  # kPa threshold
                    risk_level = "high"
                elif latest_value and latest_value > 100:
                    risk_level = "medium"
            elif sensor.sensor_type == "extensometer":
                latest_value = latest_measurement.displacement
                if latest_value and abs(latest_value) > 20:  # mm threshold
                    risk_level = "high"
                elif latest_value and abs(latest_value) > 10:
                    risk_level = "medium"
            elif sensor.sensor_type == "rain_gauge":
                latest_value = latest_measurement.rainfall
                # 24h rainfall sum would be calculated here
                if latest_value and latest_value > 100:  # mm threshold
                    risk_level = "high"
                elif latest_value and latest_value > 50:
                    risk_level = "medium"

        result.append(MapSensorData(
            sensor_id=sensor.sensor_id,
            name=sensor.name,
            latitude=sensor.latitude,
            longitude=sensor.longitude,
            sensor_type=sensor.sensor_type,
            status=sensor.status,
            latest_value=latest_value,
            risk_level=risk_level
        ))

    return result


@router.get("/dashboard/map/insar", response_model=List[InSARDataPoint])
async def get_insar_map_data(
    min_coherence: float = 0.3,
    min_velocity: Optional[float] = None,
    db: Session = Depends(get_db)
):
    """
    Get InSAR pixel data for map visualization.

    Query parameters:
    - min_coherence: minimum coherence threshold (default: 0.3)
    - min_velocity: filter by minimum velocity magnitude
    """
    query = db.query(InSARPixel).filter(InSARPixel.coherence >= min_coherence)

    if min_velocity is not None:
        query = query.filter(func.abs(InSARPixel.velocity) >= min_velocity)

    pixels = query.limit(5000).all()  # Limit to prevent overwhelming frontend

    return [
        InSARDataPoint(
            pixel_id=p.pixel_id,
            latitude=p.latitude,
            longitude=p.longitude,
            velocity=p.velocity,
            coherence=p.coherence,
            displacement=p.displacement
        )
        for p in pixels
    ]


# ==================== Alerts ====================

@router.get("/dashboard/alerts", response_model=List[RiskAlertResponse])
async def get_active_alerts(
    limit: int = 50,
    severity: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get active alerts for the dashboard.
    """
    now = datetime.utcnow()

    query = db.query(RiskAlert).filter(
        and_(
            RiskAlert.status == "active",
            RiskAlert.expires_at > now
        )
    )

    if severity:
        query = query.filter(RiskAlert.severity == severity)

    alerts = query.order_by(desc(RiskAlert.issued_at)).limit(limit).all()

    return alerts


@router.get("/dashboard/alerts/{alert_id}", response_model=RiskAlertResponse)
async def get_alert(alert_id: str, db: Session = Depends(get_db)):
    """Get details of a specific alert"""
    alert = db.query(RiskAlert).filter(RiskAlert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


# ==================== Recent Measurements ====================

@router.get("/dashboard/measurements/recent", response_model=List[MeasurementResponse])
async def get_recent_measurements(
    hours: int = 1,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get recent measurements across all sensors.
    """
    since = datetime.utcnow() - timedelta(hours=hours)

    measurements = db.query(Measurement).filter(
        Measurement.timestamp >= since
    ).order_by(Measurement.timestamp.desc()).limit(limit).all()

    return measurements


@router.get("/dashboard/measurements/timeseries/{sensor_id}")
async def get_sensor_timeseries(
    sensor_id: str,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """
    Get time-series data for a specific sensor.

    Returns data formatted for chart libraries (timestamp + value).
    """
    since = datetime.utcnow() - timedelta(hours=hours)

    sensor = db.query(Sensor).filter(Sensor.sensor_id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")

    measurements = db.query(Measurement).filter(
        and_(
            Measurement.sensor_id == sensor_id,
            Measurement.timestamp >= since
        )
    ).order_by(Measurement.timestamp.asc()).all()

    # Determine which field to use based on sensor type
    value_field = None
    unit = ""

    if sensor.sensor_type == "piezometer":
        value_field = "pore_pressure"
        unit = "kPa"
    elif sensor.sensor_type == "extensometer":
        value_field = "displacement"
        unit = "mm"
    elif sensor.sensor_type == "rain_gauge":
        value_field = "rainfall"
        unit = "mm"
    elif sensor.sensor_type == "accelerometer":
        value_field = "acceleration_z"
        unit = "g"
    else:
        value_field = "temperature"
        unit = "°C"

    timeseries = []
    for m in measurements:
        value = getattr(m, value_field, None)
        if value is not None:
            timeseries.append({
                "timestamp": m.timestamp.isoformat(),
                "value": value,
                "unit": unit
            })

    return {
        "sensor_id": sensor_id,
        "sensor_name": sensor.name,
        "sensor_type": sensor.sensor_type,
        "value_field": value_field,
        "unit": unit,
        "data": timeseries
    }


# ==================== Complete Dashboard Data ====================

@router.get("/dashboard/complete", response_model=DashboardData)
async def get_complete_dashboard_data(db: Session = Depends(get_db)):
    """
    Get all dashboard data in a single request.
    Useful for initial page load.
    """
    # Get stats
    stats = await get_dashboard_stats(db)

    # Get sensors
    sensors = await get_map_sensors(db)

    # Get InSAR data
    insar_data = await get_insar_map_data(db)

    # Get alerts
    alerts = await get_active_alerts(db)

    # Get recent measurements
    recent_measurements = await get_recent_measurements(db)

    return DashboardData(
        stats=stats,
        sensors=sensors,
        insar_data=insar_data,
        alerts=alerts,
        recent_measurements=recent_measurements
    )


# ==================== Landslide Events ====================

@router.get("/dashboard/events", response_model=List[dict])
async def get_landslide_events(
    event_type: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get landslide events for the dashboard"""
    query = db.query(LandslideEvent)

    if event_type:
        query = query.filter(LandslideEvent.event_type == event_type)

    events = query.order_by(desc(LandslideEvent.event_time)).limit(limit).all()

    return [
        {
            "event_id": e.event_id,
            "latitude": e.latitude,
            "longitude": e.longitude,
            "event_time": e.event_time.isoformat(),
            "event_type": e.event_type,
            "severity": e.severity,
            "risk_score": e.risk_score,
            "description": e.description,
            "status": e.status
        }
        for e in events
    ]


# ==================== ML Risk Prediction Endpoint ====================

@router.post("/dashboard/predict-risk")
async def predict_risk(
    latitude: float,
    longitude: float,
    radius_m: float = 500,
    db: Session = Depends(get_db)
):
    """
    Calculate risk score for a specific location using ML model.

    This endpoint aggregates nearby sensor and InSAR data and returns
    a risk assessment.
    """
    from app.ml_integration import calculate_risk_score

    risk_data = await calculate_risk_score(
        db=db,
        latitude=latitude,
        longitude=longitude,
        radius_m=radius_m
    )

    return risk_data
