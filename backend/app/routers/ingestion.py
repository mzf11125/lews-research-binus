"""
Ingestion Router - Endpoints for receiving IoT and InSAR data
Supports both HTTP and MQTT-style ingestion
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import List
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Sensor, Measurement, InSARPixel, LandslideEvent, RiskAlert
from app.schemas import (
    SensorCreate, SensorResponse,
    MeasurementCreate, MeasurementResponse, BatchMeasurementCreate,
    InSARPixelCreate, InSARPixelResponse,
    LandslideEventCreate, LandslideEventResponse
)

router = APIRouter()


# ==================== Sensor Registration ====================

@router.post("/sensors/register", response_model=SensorResponse, status_code=status.HTTP_201_CREATED)
async def register_sensor(sensor: SensorCreate, db: Session = Depends(get_db)):
    """
    Register a new IoT sensor in the system.

    Example payload:
    {
        "sensor_id": "LEWS-PZ-001",
        "name": "Piezometer Station 1",
        "latitude": -6.9175,
        "longitude": 107.6191,
        "elevation": 750,
        "sensor_type": "piezometer",
        "status": "active"
    }
    """
    # Check if sensor already exists
    existing = db.query(Sensor).filter(Sensor.sensor_id == sensor.sensor_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Sensor {sensor.sensor_id} already registered"
        )

    # Create new sensor with PostGIS point
    db_sensor = Sensor(
        sensor_id=sensor.sensor_id,
        name=sensor.name,
        latitude=sensor.latitude,
        longitude=sensor.longitude,
        elevation=sensor.elevation,
        sensor_type=sensor.sensor_type.value,
        status=sensor.status.value,
        location=f'POINT({sensor.longitude} {sensor.latitude})'
    )

    db.add(db_sensor)
    db.commit()
    db.refresh(db_sensor)

    return db_sensor


@router.get("/sensors", response_model=List[SensorResponse])
async def list_sensors(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all registered sensors"""
    sensors = db.query(Sensor).offset(skip).limit(limit).all()
    return sensors


@router.get("/sensors/{sensor_id}", response_model=SensorResponse)
async def get_sensor(sensor_id: str, db: Session = Depends(get_db)):
    """Get details of a specific sensor"""
    sensor = db.query(Sensor).filter(Sensor.sensor_id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


# ==================== IoT Measurement Ingestion ====================

@router.post("/measurements", response_model=MeasurementResponse, status_code=status.HTTP_201_CREATED)
async def create_measurement(measurement: MeasurementCreate, db: Session = Depends(get_db)):
    """
    Ingest a single sensor measurement.

    Example payload for piezometer:
    {
        "sensor_id": "LEWS-PZ-001",
        "pore_pressure": 125.5,
        "temperature": 24.5,
        "battery_level": 85
    }

    Example payload for extensometer:
    {
        "sensor_id": "LEWS-EX-001",
        "displacement": 12.3,
        "temperature": 26.0,
        "battery_level": 78
    }
    """
    # Verify sensor exists
    sensor = db.query(Sensor).filter(Sensor.sensor_id == measurement.sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail=f"Sensor {measurement.sensor_id} not found")

    # Create measurement record
    db_measurement = Measurement(
        sensor_id=measurement.sensor_id,
        timestamp=measurement.timestamp or datetime.utcnow(),
        pore_pressure=measurement.pore_pressure,
        displacement=measurement.displacement,
        rainfall=measurement.rainfall,
        acceleration_x=measurement.acceleration_x,
        acceleration_y=measurement.acceleration_y,
        acceleration_z=measurement.acceleration_z,
        tilt_x=measurement.tilt_x,
        tilt_y=measurement.tilt_y,
        soil_moisture=measurement.soil_moisture,
        temperature=measurement.temperature,
        battery_level=measurement.battery_level,
        raw_data=measurement.raw_data
    )

    db.add(db_measurement)
    db.commit()
    db.refresh(db_measurement)

    return db_measurement


@router.post("/measurements/batch", status_code=status.HTTP_201_CREATED)
async def create_batch_measurements(batch: BatchMeasurementCreate, db: Session = Depends(get_db)):
    """
    Ingest multiple measurements from a device (e.g., ESP32 gateway).

    Example payload:
    {
        "device_id": "LEWS-GTW-001",
        "readings": [
            {"sensor_id": "LEWS-PZ-001", "pore_pressure": 125.5, "temperature": 24.5},
            {"sensor_id": "LEWS-EX-001", "displacement": 12.3, "temperature": 26.0}
        ],
        "firmware_version": "1.2.0"
    }
    """
    created_count = 0
    errors = []

    for reading in batch.readings:
        sensor = db.query(Sensor).filter(Sensor.sensor_id == reading.sensor_id).first()
        if not sensor:
            errors.append({"sensor_id": reading.sensor_id, "error": "Sensor not found"})
            continue

        db_measurement = Measurement(
            sensor_id=reading.sensor_id,
            timestamp=reading.timestamp or datetime.utcnow(),
            pore_pressure=reading.pore_pressure,
            displacement=reading.displacement,
            rainfall=reading.rainfall,
            acceleration_x=reading.acceleration_x,
            acceleration_y=reading.acceleration_y,
            acceleration_z=reading.acceleration_z,
            tilt_x=reading.tilt_x,
            tilt_y=reading.tilt_y,
            soil_moisture=reading.soil_moisture,
            temperature=reading.temperature,
            battery_level=reading.battery_level,
            raw_data=reading.raw_data
        )
        db.add(db_measurement)
        created_count += 1

    db.commit()

    return {
        "device_id": batch.device_id,
        "created": created_count,
        "errors": errors,
        "message": f"Processed {created_count} measurements"
    }


@router.get("/measurements/{sensor_id}", response_model=List[MeasurementResponse])
async def get_sensor_measurements(
    sensor_id: str,
    hours: int = 24,
    limit: int = 1000,
    db: Session = Depends(get_db)
):
    """
    Get measurements for a specific sensor.

    Query parameters:
    - hours: number of hours to look back (default: 24)
    - limit: maximum number of records (default: 1000)
    """
    since = datetime.utcnow() - timedelta(hours=hours)

    measurements = db.query(Measurement).filter(
        and_(
            Measurement.sensor_id == sensor_id,
            Measurement.timestamp >= since
        )
    ).order_by(Measurement.timestamp.desc()).limit(limit).all()

    return measurements


# ==================== InSAR Data Ingestion ====================

@router.post("/insar/ingest", response_model=InSARPixelResponse, status_code=status.HTTP_201_CREATED)
async def ingest_insar_data(insar_data: InSARPixelCreate, db: Session = Depends(get_db)):
    """
    Ingest InSAR pixel data for satellite monitoring.

    Example payload:
    {
        "pixel_id": "INSAR-106-77-234",
        "latitude": -6.9175,
        "longitude": 107.6191,
        "velocity": -45.2,
        "coherence": 0.85,
        "displacement": -120.5,
        "satellite": "Sentinel-1",
        "orbit_direction": "ascending"
    }

    Note: Negative velocity indicates movement toward satellite (subsidence)
    """
    # Check if pixel exists (upsert logic)
    existing = db.query(InSARPixel).filter(InSARPixel.pixel_id == insar_data.pixel_id).first()

    if existing:
        # Update existing pixel
        existing.velocity = insar_data.velocity
        existing.coherence = insar_data.coherence
        existing.displacement = insar_data.displacement
        existing.displacement_uncertainty = insar_data.displacement_uncertainty
        existing.measurement_date = insar_data.measurement_date or datetime.utcnow()
        existing.satellite = insar_data.satellite
        existing.orbit_direction = insar_data.orbit_direction
        existing.deformation_rate = insar_data.velocity / 12  # mm/month

        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new pixel
        db_pixel = InSARPixel(
            pixel_id=insar_data.pixel_id,
            latitude=insar_data.latitude,
            longitude=insar_data.longitude,
            location=f'POINT({insar_data.longitude} {insar_data.latitude})',
            velocity=insar_data.velocity,
            coherence=insar_data.coherence,
            displacement=insar_data.displacement,
            displacement_uncertainty=insar_data.displacement_uncertainty,
            measurement_date=insar_data.measurement_date or datetime.utcnow(),
            satellite=insar_data.satellite,
            orbit_direction=insar_data.orbit_direction,
            deformation_rate=insar_data.velocity / 12
        )

        db.add(db_pixel)
        db.commit()
        db.refresh(db_pixel)

        return db_pixel


@router.post("/insar/batch", status_code=status.HTTP_201_CREATED)
async def ingest_insar_batch(insar_data: List[InSARPixelCreate], db: Session = Depends(get_db)):
    """Ingest multiple InSAR pixels at once"""
    created_count = 0
    updated_count = 0

    for data in insar_data:
        existing = db.query(InSARPixel).filter(InSARPixel.pixel_id == data.pixel_id).first()

        if existing:
            existing.velocity = data.velocity
            existing.coherence = data.coherence
            existing.displacement = data.displacement
            existing.measurement_date = data.measurement_date or datetime.utcnow()
            updated_count += 1
        else:
            db_pixel = InSARPixel(
                pixel_id=data.pixel_id,
                latitude=data.latitude,
                longitude=data.longitude,
                location=f'POINT({data.longitude} {data.latitude})',
                velocity=data.velocity,
                coherence=data.coherence,
                displacement=data.displacement,
                measurement_date=data.measurement_date or datetime.utcnow(),
                satellite=data.satellite,
                orbit_direction=data.orbit_direction,
                deformation_rate=data.velocity.velocity / 12 if hasattr(data, 'velocity') else 0
            )
            db.add(db_pixel)
            created_count += 1

    db.commit()

    return {
        "created": created_count,
        "updated": updated_count,
        "total": len(insar_data)
    }


# ==================== Landslide Event Registration ====================

@router.post("/events/landslide", response_model=LandslideEventResponse, status_code=status.HTTP_201_CREATED)
async def register_landslide_event(event: LandslideEventCreate, db: Session = Depends(get_db)):
    """
    Register a landslide event (predicted or observed).

    Example payload:
    {
        "event_id": "LEWS-EVT-2024-001",
        "latitude": -6.9175,
        "longitude": 107.6191,
        "area_sqm": 5000,
        "event_time": "2024-01-15T10:30:00Z",
        "event_type": "predicted",
        "severity": "high",
        "risk_score": 0.85,
        "confidence": 0.75,
        "description": "High risk of landslide due to heavy rainfall",
        "triggering_factors": {"rainfall_24h": 180, "displacement": 45}
    }
    """
    db_event = LandslideEvent(
        event_id=event.event_id,
        latitude=event.latitude,
        longitude=event.longitude,
        location=f'POINT({event.longitude} {event.latitude})',
        area_sqm=event.area_sqm,
        event_time=event.event_time,
        event_type=event.event_type.value,
        severity=event.severity.value,
        risk_score=event.risk_score,
        confidence=event.confidence,
        description=event.description,
        triggering_factors=event.triggering_factors,
        affected_sensors=event.affected_sensors,
        status="active"
    )

    db.add(db_event)
    db.commit()
    db.refresh(db_event)

    return db_event


# ==================== MQTT Simulation Endpoint ====================

@router.post("/mqtt/simulate")
async def simulate_mqtt_message(topic: str, payload: dict, db: Session = Depends(get_db)):
    """
    Simulate receiving an MQTT message for testing.

    Topics:
    - lews/sensors/{sensor_id}/data
    - lews/insar/update
    - lews/events/alert
    """
    topic_parts = topic.split("/")

    if topic_parts[1] == "sensors":
        # Sensor data topic: lews/sensors/{sensor_id}/data
        sensor_id = topic_parts[2]
        measurement = MeasurementCreate(sensor_id=sensor_id, **payload)
        return await create_measurement(measurement, db)

    elif topic_parts[1] == "insar":
        # InSAR data topic: lews/insar/update
        insar_data = InSARPixelCreate(**payload)
        return await ingest_insar_data(insar_data, db)

    else:
        raise HTTPException(status_code=400, detail=f"Unknown topic pattern: {topic}")
