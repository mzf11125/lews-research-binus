"""
Run All Simulators

Convenience script to run both IoT sensor nodes and InSAR simulator together.
"""

import asyncio
import sys
from sensor_node import run_all_nodes, SENSOR_LOCATIONS
from insar_ingestor import InSARSimulator


async def main():
    """Run all simulators concurrently"""

    api_url = "http://localhost:8000"
    sensor_interval = 30
    insar_interval = 120

    print("\n" + "="*60)
    print(" LEWS - Landslide Early Warning System")
    print(" Integrated Simulation Environment")
    print("="*60)
    print("\nStarting simulators:")
    print(f"  - {len(SENSOR_LOCATIONS)} IoT Sensor Nodes")
    print(f"  - InSAR Satellite Data Feed")
    print(f"\nTarget API: {api_url}")
    print("="*60 + "\n")

    # Create InSAR simulator
    insar_sim = InSARSimulator(api_url, insar_interval)

    # Create tasks
    insar_task = asyncio.create_task(insar_sim.run())
    sensors_task = asyncio.create_task(run_all_nodes(api_url, sensor_interval))

    try:
        # Run both concurrently
        await asyncio.gather(insar_task, sensors_task)
    except KeyboardInterrupt:
        print("\n\n" + "="*60)
        print("Shutting down all simulators...")
        print("="*60 + "\n")
        await insar_sim.stop()

        # Cancel tasks
        insar_task.cancel()
        sensors_task.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
