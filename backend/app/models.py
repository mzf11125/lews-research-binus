"""
Database Models for LEWS
Defines schema for sensors, measurements, InSAR data, and landslide events
"""

from sqlalchemy import Column, Integer, Float, String, DateTime, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.types import NUMERIC
from geoalchemy2 import Geometry
from datetime import datetime

from app.database import Base


class Sensor(Base):
    """IoT Sensor deployment information"""
    __tablename__ = "sensors"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    location = Column(Geometry('POINT', srid=4326))
    elevation = Column(Float)  # meters above sea level
    sensor_type = Column(String)  # 'piezometer', 'extensometer', 'rain_gauge', 'accelerometer'
    status = Column(String, default="active")  # active, inactive, maintenance
    installation_date = Column(DateTime, default=datetime.utcnow)
    latitude = Column(Float)
    longitude = Column(Float)

    measurements = relationship("Measurement", back_populates="sensor")


class Measurement(Base):
    """Time-series readings from IoT sensors"""
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String, ForeignKey("sensors.sensor_id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Measurement values (different types depending on sensor)
    pore_pressure = Column(Float)  # kPa (for piezometers)
    displacement = Column(Float)   # mm (for extensometers)
    rainfall = Column(Float)       # mm (for rain gauges)
    acceleration_x = Column(Float) # g (for accelerometers)
    acceleration_y = Column(Float)
    acceleration_z = Column(Float)
    tilt_x = Column(Float)         # degrees
    tilt_y = Column(Float)
    soil_moisture = Column(Float)  # % volumetric
    temperature = Column(Float)    # Celsius
    battery_level = Column(Float)  # %

    # Raw data payload for extensibility
    raw_data = Column(JSON)

    sensor = relationship("Sensor", back_populates="measurements")


class InSARPixel(Base):
    """InSAR (Satellite) data points for area-wide monitoring"""
    __tablename__ = "insar_pixels"

    id = Column(Integer, primary_key=True, index=True)
    pixel_id = Column(String, unique=True, index=True)
    location = Column(Geometry('POINT', srid=4326))
    latitude = Column(Float)
    longitude = Column(Longitude)

    # InSAR measurements
    velocity = Column(Float)  # mm/year - Line of Sight displacement rate
    coherence = Column(Float)  # 0-1 quality metric
    displacement = Column(Float)  # mm - cumulative displacement
    displacement_uncertainty = Column(Float)

    # Temporal info
    measurement_date = Column(DateTime, index=True)
    satellite = Column(String)  # 'Sentinel-1', 'ALOS-2', etc.
    orbit_direction = Column(String)  # 'ascending', 'descending'

    # Risk indicators
    deformation_rate = Column(Float)  # mm/month


class LandslideEvent(Base):
    """Recorded/predicted landslide events for validation and alerts"""
    __tablename__ = "landslide_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, unique=True, index=True)

    # Spatial info
    location = Column(Geometry('POLYGON', srid=4326))
    latitude = Column(Float)
    longitude = Column(Float)
    area_sqm = Column(Float)

    # Temporal info
    event_time = Column(DateTime, index=True)
    detection_time = Column(DateTime, default=datetime.utcnow)

    # Event classification
    event_type = Column(String)  # 'predicted', 'observed', 'historical'
    severity = Column(String)  # 'low', 'medium', 'high', 'critical'
    status = Column(String)  # 'active', 'verified', 'false_positive', 'historical'

    # Risk score from ML model
    risk_score = Column(Float)  # 0-1
    confidence = Column(Float)  # 0-1

    # Contributing factors
    triggering_factors = Column(JSON)  # {'rainfall': mm, 'displacement': mm, etc.}
    affected_sensors = Column(JSON)  # list of sensor_ids

    # Description
    description = Column(Text)
    notes = Column(Text)


class RiskAlert(Base):
    """Active alerts for the dashboard"""
    __tablename__ = "risk_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String, unique=True, index=True)

    # Alert classification
    alert_level = Column(String)  # 'advisory', 'watch', 'warning'
    severity = Column(String)  # 'low', 'medium', 'high', 'extreme'

    # Spatial info
    location = Column(Geometry('POLYGON', srid=4326))
    latitude = Column(Float)
    longitude = Column(Float)
    radius_m = Column(Float)  # affected area radius

    # Temporal info
    issued_at = Column(DateTime, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime)
    cancelled_at = Column(DateTime, nullable=True)

    # Status
    status = Column(String, default="active")  # active, expired, cancelled

    # Risk details
    risk_score = Column(Float)
    primary_factors = Column(JSON)  # ['heavy_rainfall', 'ground_movement', etc.]
    recommended_actions = Column(JSON)

    # Related data
    related_sensors = Column(JSON)
    related_insar_pixels = Column(JSON)

    # Message
    title = Column(String)
    message = Column(Text)


# Column name fix
InSARPixel.longitude = Column("longitude", Float)
