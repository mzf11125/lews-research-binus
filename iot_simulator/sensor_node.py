"""
ESP32 Sensor Node Simulator

Simulates IoT sensor nodes that send telemetry data to the LEWS backend.
Each node represents a different sensor type (piezometer, extensometer, rain gauge, etc.).
"""

import asyncio
import aiohttp
import random
import time
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
import json


# Sensor configuration for a landslide-prone area in Indonesia (e.g., Bogor area)
SENSOR_LOCATIONS = [
    {
        "sensor_id": "LEWS-PZ-001",
        "name": "Piezometer Station 1",
        "sensor_type": "piezometer",
        "latitude": -6.5950,
        "longitude": 106.7920,
        "elevation": 350,
    },
    {
        "sensor_id": "LEWS-PZ-002",
        "name": "Piezometer Station 2",
        "sensor_type": "piezometer",
        "latitude": -6.5980,
        "longitude": 106.7950,
        "elevation": 380,
    },
    {
        "sensor_id": "LEWS-EX-001",
        "name": "Extensometer Station 1",
        "sensor_type": "extensometer",
        "latitude": -6.5965,
        "longitude": 106.7935,
        "elevation": 365,
    },
    {
        "sensor_id": "LEWS-RG-001",
        "name": "Rain Gauge Station 1",
        "sensor_type": "rain_gauge",
        "latitude": -6.5970,
        "longitude": 106.7940,
        "elevation": 370,
    },
    {
        "sensor_id": "LEWS-AC-001",
        "name": "Accelerometer Station 1",
        "sensor_type": "accelerometer",
        "latitude": -6.5955,
        "longitude": 106.7925,
        "elevation": 355,
    },
]


@dataclass
class SensorReading:
    """Sensor reading data structure"""
    sensor_id: str
    timestamp: Optional[str] = None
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

    def to_dict(self):
        data = asdict(self)
        # Remove None values
        return {k: v for k, v in data.items() if v is not None}


class SensorNode:
    """Simulated ESP32 sensor node"""

    def __init__(
        self,
        config: Dict[str, Any],
        api_url: str = "http://localhost:8000",
        interval: float = 60
    ):
        self.config = config
        self.api_url = api_url
        self.interval = interval
        self.session: Optional[aiohttp.ClientSession] = None

        # Initialize baseline values based on sensor type
        self.baseline = self._initialize_baseline()

        # Current state for drift simulation
        self.current_values = self.baseline.copy()
        self.is_alert_condition = False

    def _initialize_baseline(self) -> Dict[str, float]:
        """Initialize baseline sensor readings based on sensor type"""

        sensor_type = self.config["sensor_type"]
        elevation = self.config.get("elevation", 500)

        baselines = {
            "piezometer": {
                "pore_pressure": random.uniform(30, 60),  # kPa
                "temperature": random.uniform(22, 26),     # Celsius
                "battery_level": random.uniform(80, 100),
            },
            "extensometer": {
                "displacement": random.uniform(-2, 2),     # mm
                "tilt_x": random.uniform(-1, 1),           # degrees
                "tilt_y": random.uniform(-1, 1),
                "temperature": random.uniform(23, 27),
                "battery_level": random.uniform(75, 100),
            },
            "rain_gauge": {
                "rainfall": 0,                             # mm (accumulated)
                "temperature": random.uniform(21, 28),
                "battery_level": random.uniform(85, 100),
            },
            "accelerometer": {
                "acceleration_x": random.uniform(-0.02, 0.02),  # g
                "acceleration_y": random.uniform(-0.02, 0.02),
                "acceleration_z": random.uniform(0.98, 1.02),
                "temperature": random.uniform(22, 26),
                "battery_level": random.uniform(70, 95),
            },
        }

        return baselines.get(sensor_type, {})

    def generate_reading(self) -> SensorReading:
        """Generate a new sensor reading with some randomness"""

        # Simulate alert conditions occasionally
        if random.random() < 0.02:  # 2% chance of entering alert state
            self.is_alert_condition = not self.is_alert_condition

        # Apply drift and randomness
        self._update_values()

        return SensorReading(
            sensor_id=self.config["sensor_id"],
            timestamp=datetime.utcnow().isoformat(),
            **self.current_values
        )

    def _update_values(self):
        """Update current values with drift and randomness"""

        for key, base_value in self.baseline.items():
            if key == "battery_level":
                # Battery slowly drains
                self.current_values[key] = max(0, base_value - random.uniform(0, 0.1))
            elif key == "rainfall":
                # Rainfall accumulates during alert conditions
                if self.is_alert_condition:
                    self.current_values[key] = random.uniform(5, 25)  # Heavy rain
                else:
                    self.current_values[key] = random.uniform(0, 5)    # Light/no rain
            elif key == "pore_pressure":
                # Pore pressure increases during alert (rain + saturation)
                if self.is_alert_condition:
                    self.current_values[key] = min(200, base_value + random.uniform(20, 50))
                else:
                    self.current_values[key] = base_value + random.uniform(-5, 5)
            elif key == "displacement":
                # Displacement increases during alert
                if self.is_alert_condition:
                    # Negative = downward movement
                    self.current_values[key] = min(50, base_value + random.uniform(5, 15))
                else:
                    self.current_values[key] = base_value + random.uniform(-1, 1)
            else:
                # Other values have small random variations
                variation = base_value * 0.05
                self.current_values[key] = base_value + random.uniform(-variation, variation)

    async def register_sensor(self) -> bool:
        """Register this sensor with the backend"""

        url = f"{self.api_url}/api/v1/sensors/register"

        payload = {
            "sensor_id": self.config["sensor_id"],
            "name": self.config["name"],
            "latitude": self.config["latitude"],
            "longitude": self.config["longitude"],
            "elevation": self.config.get("elevation"),
            "sensor_type": self.config["sensor_type"],
            "status": "active"
        }

        try:
            if self.session is None:
                self.session = aiohttp.ClientSession()

            async with self.session.post(url, json=payload) as response:
                if response.status in [200, 201]:
                    print(f"✓ Sensor {self.config['sensor_id']} registered successfully")
                    return True
                else:
                    error = await response.text()
                    print(f"✗ Failed to register {self.config['sensor_id']}: {error}")
                    return False
        except Exception as e:
            print(f"✗ Error registering {self.config['sensor_id']}: {e}")
            return False

    async def send_reading(self, reading: SensorReading) -> bool:
        """Send a sensor reading to the backend"""

        url = f"{self.api_url}/api/v1/measurements"

        try:
            if self.session is None:
                self.session = aiohttp.ClientSession()

            async with self.session.post(url, json=reading.to_dict()) as response:
                if response.status == 201:
                    print(f"✓ {reading.sensor_id}: {self._format_reading(reading)}")
                    return True
                else:
                    return False
        except Exception as e:
            print(f"✗ Error sending reading: {e}")
            return False

    def _format_reading(self, reading: SensorReading) -> str:
        """Format reading for display"""

        if reading.pore_pressure:
            return f"Pore Pressure: {reading.pore_pressure:.1f} kPa"
        elif reading.displacement:
            return f"Displacement: {reading.displacement:.1f} mm"
        elif reading.rainfall:
            return f"Rainfall: {reading.rainfall:.1f} mm"
        elif reading.acceleration_z:
            return f"Accel Z: {reading.acceleration_z:.3f} g"
        else:
            return "Reading sent"

    async def run(self):
        """Main simulation loop"""

        print(f"\n{'='*50}")
        print(f"Starting Sensor Node: {self.config['name']}")
        print(f"  Type: {self.config['sensor_type']}")
        print(f"  Location: {self.config['latitude']:.4f}, {self.config['longitude']:.4f}")
        print(f"  Interval: {self.interval} seconds")
        print(f"{'='*50}\n")

        # Register sensor
        await self.register_sensor()

        # Main loop
        while True:
            reading = self.generate_reading()
            await self.send_reading(reading)
            await asyncio.sleep(self.interval)

    async def stop(self):
        """Cleanup resources"""

        if self.session:
            await self.session.close()


async def run_all_nodes(api_url: str = "http://localhost:8000", interval: float = 30):
    """Run all sensor nodes concurrently"""

    nodes = [
        SensorNode(config, api_url, interval)
        for config in SENSOR_LOCATIONS
    ]

    tasks = [asyncio.create_task(node.run()) for node in nodes]

    try:
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        print("\n\nShutting down sensor nodes...")
        for node in nodes:
            await node.stop()
        for task in tasks:
            task.cancel()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LEWS IoT Sensor Node Simulator")
    parser.add_argument("--api-url", default="http://localhost:8000", help="Backend API URL")
    parser.add_argument("--interval", type=float, default=30, help="Reading interval in seconds")
    parser.add_argument("--sensor-id", help="Run only this sensor ID")

    args = parser.parse_args()

    if args.sensor_id:
        # Run single sensor
        config = next((s for s in SENSOR_LOCATIONS if s["sensor_id"] == args.sensor_id), None)
        if config:
            node = SensorNode(config, args.api_url, args.interval)
            asyncio.run(node.run())
        else:
            print(f"Sensor {args.sensor_id} not found")
    else:
        # Run all sensors
        asyncio.run(run_all_nodes(args.api_url, args.interval))
