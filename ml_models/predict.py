"""
ML Predictor for LEWS

Loads trained models and provides prediction functionality
for the backend API.
"""

import os
import pickle
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional

from config import SAVED_MODEL_PATH, SCALER_PATH, FEATURE_COLUMNS, RISK_THRESHOLDS


class LandslidePredictor:
    """Landslide risk prediction using trained ML models"""

    def __init__(self):
        self.classifier = None
        self.regressor = None
        self.scaler = None
        self.models_loaded = False

    def load_models(self):
        """Load trained models from disk"""

        try:
            clf_path = SAVED_MODEL_PATH.replace(".pkl", "_classifier.pkl")
            reg_path = SAVED_MODEL_PATH.replace(".pkl", "_regressor.pkl")

            if os.path.exists(clf_path):
                with open(clf_path, "rb") as f:
                    self.classifier = pickle.load(f)

            if os.path.exists(reg_path):
                with open(reg_path, "rb") as f:
                    self.regressor = pickle.load(f)

            if os.path.exists(SCALER_PATH):
                with open(SCALER_PATH, "rb") as f:
                    self.scaler = pickle.load(f)

            self.models_loaded = bool(self.classifier and self.regressor and self.scaler)

            if self.models_loaded:
                print("ML models loaded successfully")
            else:
                print("Warning: Some models could not be loaded")

        except Exception as e:
            print(f"Error loading models: {e}")
            self.models_loaded = False

    def predict(
        self,
        features: Dict[str, Any],
        use_fallback: bool = True
    ) -> Dict[str, Any]:
        """
        Predict landslide risk for given features.

        Args:
            features: Dictionary of feature values
            use_fallback: Use heuristic fallback if models not loaded

        Returns:
            Dictionary with risk_score, landslide_probability, and risk_level
        """

        # Prepare feature vector
        feature_values = []
        for col in FEATURE_COLUMNS:
            value = features.get(col, 0)
            # Use defaults for missing features
            if value is None:
                defaults = {
                    "pore_pressure": 50,
                    "displacement": 0,
                    "rainfall_24h": 0,
                    "soil_moisture": 25,
                    "insar_velocity": -10,
                    "insar_coherence": 0.7,
                    "elevation": 800,
                    "slope_angle": 20,
                    "temperature": 25
                }
                value = defaults.get(col, 0)
            feature_values.append(value)

        X = np.array([feature_values])

        # Use ML models if available
        if self.models_loaded:
            try:
                X_scaled = self.scaler.transform(X)
                landslide_prob = self.classifier.predict_proba(X_scaled)[0, 1]
                risk_score = self.regressor.predict(X_scaled)[0]
            except Exception as e:
                print(f"Prediction error: {e}, using fallback")
                landslide_prob, risk_score = self._fallback_prediction(features)
        else:
            if use_fallback:
                landslide_prob, risk_score = self._fallback_prediction(features)
            else:
                raise RuntimeError("Models not loaded and fallback disabled")

        # Combine probabilities (weighted average)
        combined_risk = (landslide_prob * 0.6 + risk_score * 0.4)
        combined_risk = np.clip(combined_risk, 0, 1)

        # Determine risk level
        risk_level = self._get_risk_level(combined_risk)

        return {
            "risk_score": round(combined_risk, 3),
            "landslide_probability": round(landslide_prob, 3),
            "risk_level": risk_level,
            "features_used": features
        }

    def _fallback_prediction(self, features: Dict[str, Any]) -> tuple:
        """Heuristic fallback when ML models are not available"""

        risk = 0.0

        # Pore pressure risk
        pp = features.get("pore_pressure", 0)
        risk += min(pp / 200, 1) * 0.25

        # Displacement risk
        disp = features.get("displacement", 0)
        risk += min(abs(disp) / 50, 1) * 0.25

        # Rainfall risk
        rain = features.get("rainfall_24h", 0)
        risk += min(rain / 150, 1) * 0.20

        # InSAR velocity risk
        vel = features.get("insar_velocity", 0)
        risk += max(0, -vel / 100) * 0.15

        # Slope risk
        slope = features.get("slope_angle", 0)
        risk += min(max(slope - 10, 0) / 35, 1) * 0.15

        risk = min(risk, 1.0)

        return risk, risk

    def _get_risk_level(self, risk_score: float) -> str:
        """Convert risk score to risk level category"""

        if risk_score >= RISK_THRESHOLDS["critical"]:
            return "critical"
        elif risk_score >= RISK_THRESHOLDS["high"]:
            return "high"
        elif risk_score >= RISK_THRESHOLDS["medium"]:
            return "medium"
        else:
            return "low"

    def predict_batch(self, features_list: list) -> list:
        """Predict for multiple feature sets"""

        return [self.predict(f) for f in features_list]


# Global predictor instance
_predictor = None


def get_predictor() -> LandslidePredictor:
    """Get or create the global predictor instance"""

    global _predictor

    if _predictor is None:
        _predictor = LandslidePredictor()
        _predictor.load_models()

    return _predictor


# Convenience function
def predict_risk(features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Predict landslide risk for given features.

    Example usage:
    >>> risk = predict_risk({
    ...     "pore_pressure": 150,
    ...     "displacement": 25,
    ...     "rainfall_24h": 120,
    ...     "insar_velocity": -45
    ... })
    >>> print(risk["risk_level"])
    'high'
    """
    predictor = get_predictor()
    return predictor.predict(features)


if __name__ == "__main__":
    # Test the predictor
    print("Testing LEWS Risk Predictor...")

    test_cases = [
        {
            "name": "Normal conditions",
            "features": {
                "pore_pressure": 40,
                "displacement": 2,
                "rainfall_24h": 10,
                "soil_moisture": 25,
                "insar_velocity": -5,
                "insar_coherence": 0.85,
                "elevation": 800,
                "slope_angle": 20,
                "temperature": 25
            }
        },
        {
            "name": "Heavy rainfall",
            "features": {
                "pore_pressure": 160,
                "displacement": 15,
                "rainfall_24h": 180,
                "soil_moisture": 42,
                "insar_velocity": -35,
                "insar_coherence": 0.75,
                "elevation": 1000,
                "slope_angle": 32,
                "temperature": 22
            }
        },
        {
            "name": "Critical risk",
            "features": {
                "pore_pressure": 190,
                "displacement": 45,
                "rainfall_24h": 220,
                "soil_moisture": 48,
                "insar_velocity": -70,
                "insar_coherence": 0.65,
                "elevation": 1200,
                "slope_angle": 40,
                "temperature": 20
            }
        }
    ]

    for test in test_cases:
        result = predict_risk(test["features"])
        print(f"\n{test['name']}:")
        print(f"  Risk Score: {result['risk_score']}")
        print(f"  Probability: {result['landslide_probability']*100:.1f}%")
        print(f"  Level: {result['risk_level'].upper()}")
