"""
Pydantic Schemas for Request/Response Validation
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class SensorType(str, Enum):
    PIEZOMETER = "piezometer"
    EXTENSOMETER = "extensometer"
    RAIN_GAUGE = "rain_gauge"
    ACCELEROMETER = "accelerometer"
    MULTI_SENSOR = "multi_sensor"


class SensorStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"


# === Sensor Schemas ===
class SensorBase(BaseModel):
    sensor_id: str
    name: str
    latitude: float
    longitude: float
    elevation: Optional[float] = None
    sensor_type: SensorType
    status: SensorStatus = SensorStatus.ACTIVE


class SensorCreate(SensorBase):
    pass


class SensorResponse(SensorBase):
    id: int
    installation_date: datetime

    class Config:
        from_attributes = True


# === Measurement Schemas ===
class MeasurementBase(BaseModel):
    sensor_id: str
    timestamp: Optional[datetime] = None

    # Measurement values
    pore_pressure: Optional[float] = None
    displacement: Optional[float] = None
    rainfall: Optional[float] = None
    acceleration_x: Optional[float] = None
    acceleration_y: Optional[float] = None
    acceleration_z: Optional[float] = None
    tilt_x: Optional[float] = None
    tilt_y: Optional[float] = None
    soil_moisture: Optional[float] = None
    temperature: Optional[float] = None
    battery_level: Optional[float] = None

    # Raw data for extensibility
    raw_data: Optional[Dict[str, Any]] = None


class MeasurementCreate(MeasurementBase):
    pass


class MeasurementResponse(MeasurementBase):
    id: int

    class Config:
        from_attributes = True


# === Batch Measurement Schema ===
class BatchMeasurementCreate(BaseModel):
    """Batch ingestion for multiple sensor readings"""
    device_id: str = Field(..., description="ESP32 device identifier")
    readings: List[MeasurementCreate] = Field(..., description="Array of sensor readings")
    firmware_version: Optional[str] = None


# === InSAR Schemas ===
class InSARPixelBase(BaseModel):
    pixel_id: str
    latitude: float
    longitude: float
    velocity: float  # mm/year
    coherence: float  # 0-1
    displacement: Optional[float] = None
    displacement_uncertainty: Optional[float] = None
    measurement_date: Optional[datetime] = None
    satellite: str = "Sentinel-1"
    orbit_direction: str = "ascending"


class InSARPixelCreate(InSARPixelBase):
    pass


class InSARPixelResponse(InSARPixelBase):
    id: int

    class Config:
        from_attributes = True


# === Landslide Event Schemas ===
class EventType(str, Enum):
    PREDICTED = "predicted"
    OBSERVED = "observed"
    HISTORICAL = "historical"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class LandslideEventBase(BaseModel):
    event_id: str
    latitude: float
    longitude: float
    area_sqm: Optional[float] = None
    event_time: datetime
    event_type: EventType
    severity: Severity
    risk_score: float = Field(..., ge=0, le=1)
    confidence: Optional[float] = Field(None, ge=0, le=1)
    description: Optional[str] = None
    triggering_factors: Optional[Dict[str, Any]] = None
    affected_sensors: Optional[List[str]] = None


class LandslideEventCreate(LandslideEventBase):
    pass


class LandslideEventResponse(LandslideEventBase):
    id: int
    detection_time: datetime
    status: str

    class Config:
        from_attributes = True


# === Alert Schemas ===
class AlertLevel(str, Enum):
    ADVISORY = "advisory"
    WATCH = "watch"
    WARNING = "warning"


class RiskAlertBase(BaseModel):
    alert_id: str
    alert_level: AlertLevel
    severity: Severity
    latitude: float
    longitude: float
    radius_m: float
    risk_score: float = Field(..., ge=0, le=1)
    title: str
    message: str
    recommended_actions: Optional[List[str]] = None
    expires_at: Optional[datetime] = None


class RiskAlertCreate(RiskAlertBase):
    pass


class RiskAlertResponse(RiskAlertBase):
    id: int
    issued_at: datetime
    status: str
    primary_factors: Optional[List[str]] = None

    class Config:
        from_attributes = True


# === Dashboard Response Schemas ===
class DashboardStats(BaseModel):
    """Overall system statistics"""
    total_sensors: int
    active_sensors: int
    total_alerts: int
    active_alerts: int
    total_measurements_24h: int
    high_risk_areas: int


class SensorDataPoint(BaseModel):
    """Single sensor data point for charts"""
    timestamp: datetime
    value: float
    sensor_id: str


class MapSensorData(BaseModel):
    """Sensor data for map visualization"""
    sensor_id: str
    name: str
    latitude: float
    longitude: float
    sensor_type: str
    status: str
    latest_value: Optional[float] = None
    risk_level: Optional[str] = None


class InSARDataPoint(BaseModel):
    """InSAR data for map visualization"""
    pixel_id: str
    latitude: float
    longitude: float
    velocity: float
    coherence: float
    displacement: Optional[float] = None


class DashboardData(BaseModel):
    """Complete dashboard data"""
    stats: DashboardStats
    sensors: List[MapSensorData]
    insar_data: List[InSARDataPoint]
    alerts: List[RiskAlertResponse]
    recent_measurements: List[MeasurementResponse]
