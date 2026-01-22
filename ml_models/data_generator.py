"""
Synthetic Data Generator for LEWS ML Training

Generates mock training data that simulates:
- IoT sensor readings (piezometer, extensometer, rain gauge)
- InSAR satellite measurements
- Landslide event labels

This simulates a realistic dataset for training the risk prediction model.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Tuple


class LandslideDataGenerator:
    """Generate synthetic landslide monitoring data for ML training"""

    def __init__(self, seed: int = 42):
        np.random.seed(seed)

        # Define realistic parameter ranges
        self.pore_pressure_range = (0, 200)  # kPa
        self.displacement_range = (-50, 50)  # mm
        self.rainfall_range = (0, 300)  # mm/24h
        self.soil_moisture_range = (10, 45)  # %
        self.velocity_range = (-100, 20)  # mm/year (negative = subsidence)
        self.coherence_range = (0.2, 1.0)  # 0-1
        self.elevation_range = (500, 1500)  # meters (typical landslide prone areas)
        self.slope_range = (10, 45)  # degrees
        self.temperature_range = (15, 35)  # Celsius

    def generate_sensor_data(self, n_samples: int = 1000) -> pd.DataFrame:
        """Generate synthetic sensor readings"""

        data = {
            "pore_pressure": np.random.uniform(*self.pore_pressure_range, n_samples),
            "displacement": np.random.uniform(*self.displacement_range, n_samples),
            "rainfall_24h": np.random.exponential(30, n_samples),  # Skewed distribution
            "soil_moisture": np.random.uniform(*self.soil_moisture_range, n_samples),
            "insar_velocity": np.random.normal(-20, 25, n_samples),  # Skewed negative
            "insar_coherence": np.random.beta(5, 2, n_samples),  # Mostly high coherence
            "elevation": np.random.uniform(*self.elevation_range, n_samples),
            "slope_angle": np.random.uniform(*self.slope_range, n_samples),
            "temperature": np.random.uniform(*self.temperature_range, n_samples),
        }

        df = pd.DataFrame(data)

        # Add correlations (make features more realistic)
        # Higher rainfall -> higher pore pressure
        df["pore_pressure"] += df["rainfall_24h"] * 0.3
        df["pore_pressure"] = np.clip(df["pore_pressure"], 0, 250)

        # Higher rainfall -> higher soil moisture
        df["soil_moisture"] += df["rainfall_24h"] * 0.05
        df["soil_moisture"] = np.clip(df["soil_moisture"], 10, 50)

        # Steeper slopes -> more displacement
        df["displacement"] += (df["slope_angle"] - 20) * 0.5
        df["displacement"] = np.clip(df["displacement"], -60, 60)

        return df

    def calculate_risk_score(self, df: pd.DataFrame) -> np.ndarray:
        """
        Calculate risk score based on physical relationships.

        Risk factors (simplified):
        - High pore pressure (> 150 kPa) increases risk
        - High displacement (> 20 mm) increases risk
        - Heavy rainfall (> 100 mm/24h) increases risk
        - High InSAR subsidence velocity (< -30 mm/yr) increases risk
        - Steep slopes (> 30 degrees) increases risk
        """

        risk = np.zeros(len(df))

        # Pore pressure risk
        pp_risk = np.clip(df["pore_pressure"] / 200, 0, 1) * 0.25

        # Displacement risk
        disp_risk = np.clip(np.abs(df["displacement"]) / 50, 0, 1) * 0.25

        # Rainfall risk
        rain_risk = np.clip(df["rainfall_24h"] / 150, 0, 1) * 0.2

        # InSAR velocity risk
        vel_risk = np.clip(-df["insar_velocity"] / 100, 0, 1) * 0.15

        # Slope risk
        slope_risk = np.clip((df["slope_angle"] - 10) / 35, 0, 1) * 0.15

        risk = pp_risk + disp_risk + rain_risk + vel_risk + slope_risk

        return np.clip(risk, 0, 1)

    def generate_dataset(
        self,
        n_samples: int = 5000,
        landslide_ratio: float = 0.1
    ) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Generate complete dataset with features and labels.

        Args:
            n_samples: Total number of samples
            landslide_ratio: Ratio of positive (landslide) samples

        Returns:
            features (DataFrame), labels (ndarray)
        """

        df = self.generate_sensor_data(n_samples)
        risk_scores = self.calculate_risk_score(df)

        # Create binary labels based on risk score
        # Use some randomness to make it more realistic
        labels = (risk_scores + np.random.normal(0, 0.1, n_samples) > 0.6).astype(int)

        # Ensure we have the right ratio of landslide events
        n_landslides = int(n_samples * landslide_ratio)
        current_landslides = labels.sum()

        if current_landslides < n_landslides:
            # Add more landslide samples
            additional = n_landslides - current_landslides
            high_risk_indices = np.where(risk_scores > 0.5)[0]
            if len(high_risk_indices) > additional:
                labels[np.random.choice(high_risk_indices, additional, replace=False)] = 1

        elif current_landslides > n_landslides:
            # Remove some landslide samples
            excess = current_landslides - n_landslides
            landslide_indices = np.where(labels == 1)[0]
            if len(landslide_indices) > excess:
                labels[np.random.choice(landslide_indices, excess, replace=False)] = 0

        return df, labels, risk_scores

    def generate_time_series(
        self,
        n_days: int = 365,
        n_sensors: int = 10,
        landslide_day: int = None
    ) -> pd.DataFrame:
        """
        Generate time-series data for multiple sensors.

        Args:
            n_days: Number of days to generate
            n_sensors: Number of sensors
            landslide_day: Day when landslide occurs (random if None)

        Returns:
            DataFrame with time-series data
        """

        if landslide_day is None:
            landslide_day = np.random.randint(100, n_days - 50)

        dates = pd.date_range(
            start=datetime.now() - timedelta(days=n_days),
            periods=n_days,
            freq="D"
        )

        data = []

        for sensor_id in range(n_sensors):
            # Base values for this sensor
            base_pore_pressure = np.random.uniform(30, 80)
            base_displacement = np.random.uniform(-5, 5)

            for day, date in enumerate(dates):
                # Add daily variation
                daily_rainfall = max(0, np.random.exponential(10))

                # Pre-landslide: increasing pore pressure and displacement
                if day >= landslide_day - 14:
                    progress = (day - (landslide_day - 14)) / 14
                    pore_pressure = base_pore_pressure + progress * 80 + np.random.normal(0, 5)
                    displacement = base_displacement - progress * 25 + np.random.normal(0, 2)

                    # Heavy rain before landslide
                    if day >= landslide_day - 3:
                        daily_rainfall += np.random.uniform(50, 150)
                else:
                    pore_pressure = base_pore_pressure + np.random.normal(0, 10)
                    displacement = base_displacement + np.random.normal(0, 3)

                data.append({
                    "date": date,
                    "sensor_id": f"SENSOR-{sensor_id:03d}",
                    "pore_pressure": max(0, pore_pressure),
                    "displacement": displacement,
                    "rainfall_24h": daily_rainfall,
                    "soil_moisture": np.random.uniform(20, 40),
                    "is_landslide_period": day >= landslide_day - 1 and day <= landslide_day + 2
                })

        return pd.DataFrame(data)


# Standalone function for easy importing
def generate_training_data(n_samples: int = 5000):
    """Generate training dataset"""
    generator = LandslideDataGenerator()
    features, labels, risk_scores = generator.generate_dataset(n_samples)
    return features, labels, risk_scores


if __name__ == "__main__":
    # Generate sample data for testing
    generator = LandslideDataGenerator()
    features, labels, risk_scores = generator.generate_dataset(1000)

    print("Generated training data:")
    print(f"Features shape: {features.shape}")
    print(f"Labels distribution: {np.bincount(labels)}")
    print(f"Risk score range: {risk_scores.min():.3f} - {risk_scores.max():.3f}")
    print(f"\nFeature statistics:")
    print(features.describe())

    # Generate time series
    ts_data = generator.generate_time_series(n_days=100, n_sensors=5)
    print(f"\nTime-series data shape: {ts_data.shape}")
    print(ts_data.head())
