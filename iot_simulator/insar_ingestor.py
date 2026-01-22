"""
InSAR Data Ingestion Simulator

Simulates satellite data ingestion for InSAR (Interferometric Synthetic Aperture Radar)
measurements used for ground deformation monitoring.
"""

import asyncio
import aiohttp
import random
import numpy as np
from datetime import datetime
from typing import List, Dict
import json


# Generate a grid of InSAR pixels for monitoring area
# Bogor area, Indonesia (landslide-prone region)
IN_SAR_BOUNDS = {
    "min_lat": -6.65,
    "max_lat": -6.55,
    "min_lon": 106.78,
    "max_lon": 106.82,
    "grid_spacing": 0.005  # ~500m spacing
}


def generate_insar_grid() -> List[Dict]:
    """Generate a grid of InSAR pixels for the monitoring area"""

    pixels = []
    lat = IN_SAR_BOUNDS["min_lat"]

    pixel_id = 0
    while lat <= IN_SAR_BOUNDS["max_lat"]:
        lon = IN_SAR_BOUNDS["min_lon"]
        while lon <= IN_SAR_BOUNDS["max_lon"]:
            pixels.append({
                "pixel_id": f"INSAR-{int(lat*10000)}-{int(lon*10000)}",
                "latitude": lat,
                "longitude": lon,
            })
            lon += IN_SAR_BOUNDS["grid_spacing"]
            pixel_id += 1
        lat += IN_SAR_BOUNDS["grid_spacing"]

    return pixels


def generate_insar_pixel_data(base_pixel: Dict, alert_mode: bool = False) -> Dict:
    """Generate InSAR measurement data for a pixel"""

    # Base velocity (subsidence is negative)
    # Normal: -5 to -15 mm/year, Alert: -30 to -70 mm/year
    if alert_mode:
        velocity = random.uniform(-70, -30)
        coherence = random.uniform(0.5, 0.85)  # Lower coherence during deformation
        displacement = random.uniform(-150, -50)
    else:
        velocity = random.uniform(-15, -5)
        coherence = random.uniform(0.7, 0.95)
        displacement = random.uniform(-30, -5)

    return {
        "pixel_id": base_pixel["pixel_id"],
        "latitude": base_pixel["latitude"],
        "longitude": base_pixel["longitude"],
        "velocity": round(velocity, 2),
        "coherence": round(coherence, 3),
        "displacement": round(displacement, 2),
        "displacement_uncertainty": round(random.uniform(2, 8), 2),
        "measurement_date": datetime.utcnow().isoformat(),
        "satellite": random.choice(["Sentinel-1A", "Sentinel-1B"]),
        "orbit_direction": random.choice(["ascending", "descending"])
    }


class InSARSimulator:
    """Simulates InSAR satellite data ingestion"""

    def __init__(
        self,
        api_url: str = "http://localhost:8000",
        interval: int = 300  # 5 minutes
    ):
        self.api_url = api_url
        self.interval = interval
        self.session = None
        self.pixels = generate_insar_grid()
        self.alert_mode = False

    async def ingest_batch(self, batch_size: int = 50) -> bool:
        """Ingest a batch of InSAR pixels"""

        # Sample random pixels from grid
        sample_pixels = random.sample(
            self.pixels,
            min(batch_size, len(self.pixels))
        )

        payload = [
            generate_insar_pixel_data(p, alert_mode=self.alert_mode)
            for p in sample_pixels
        ]

        url = f"{self.api_url}/api/v1/insar/batch"

        try:
            if self.session is None:
                self.session = aiohttp.ClientSession()

            async with self.session.post(url, json=payload) as response:
                if response.status == 201:
                    result = await response.json()
                    print(f"✓ InSAR batch: {result.get('total', 0)} pixels processed")
                    return True
                else:
                    error = await response.text()
                    print(f"✗ InSAR batch failed: {error}")
                    return False
        except Exception as e:
            print(f"✗ InSAR ingestion error: {e}")
            return False

    async def run(self):
        """Main simulation loop"""

        print(f"\n{'='*50}")
        print("InSAR Data Simulator")
        print(f"  Monitoring area: {len(self.pixels)} pixels")
        print(f"  Bounds: {IN_SAR_BOUNDS}")
        print(f"  Interval: {self.interval} seconds")
        print(f"{'='*50}\n")

        # Initial ingest
        print("Performing initial InSAR data ingest...")
        await self.ingest_batch(batch_size=100)

        # Main loop
        iteration = 0
        while True:
            iteration += 1

            # Toggle alert mode occasionally
            if iteration % 10 == 0:
                self.alert_mode = not self.alert_mode
                status = "ALERT" if self.alert_mode else "normal"
                print(f"\n>>> Entering {status} mode <<<\n")

            await self.ingest_batch(batch_size=30)
            await asyncio.sleep(self.interval)

    async def stop(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()


async def main():
    """Main entry point"""

    import argparse

    parser = argparse.ArgumentParser(description="LEWS InSAR Data Simulator")
    parser.add_argument("--api-url", default="http://localhost:8000", help="Backend API URL")
    parser.add_argument("--interval", type=int, default=300, help="Update interval in seconds")

    args = parser.parse_args()

    simulator = InSARSimulator(args.api_url, args.interval)
    try:
        await simulator.run()
    except KeyboardInterrupt:
        print("\n\nShutting down InSAR simulator...")
        await simulator.stop()


if __name__ == "__main__":
    asyncio.run(main())
