"""
ML Model Training Script for LEWS Risk Prediction

Trains a Random Forest classifier to predict landslide risk
based on IoT and InSAR features.
"""

import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    classification_report, confusion_matrix,
    mean_squared_error, r2_score
)
from datetime import datetime

from config import SAVED_MODEL_PATH, SCALER_PATH, FEATURE_COLUMNS, RISK_THRESHOLDS
from data_generator import LandslideDataGenerator


def train_classifier(X, y):
    """Train a Random Forest classifier for landslide prediction"""

    print("Training Random Forest Classifier...")
    print(f"Training samples: {len(X)}")
    print(f"Positive samples: {y.sum()} ({y.sum()/len(y)*100:.1f}%)")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train Random Forest
    rf_clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        min_samples_split=10,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    rf_clf.fit(X_train, y_train)

    # Evaluate
    y_pred = rf_clf.predict(X_test)
    y_prob = rf_clf.predict_proba(X_test)[:, 1]

    print("\n=== Classification Results ===")
    print(f"Training accuracy: {rf_clf.score(X_train, y_train):.3f}")
    print(f"Test accuracy: {rf_clf.score(X_test, y_test):.3f}")

    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["No Landslide", "Landslide"]))

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # Cross-validation
    cv_scores = cross_val_score(rf_clf, X, y, cv=5, scoring="f1")
    print(f"\n5-Fold CV F1 Score: {cv_scores.mean():.3f} (+/- {cv_scores.std()*2:.3f})")

    # Feature importance
    feature_importance = pd.DataFrame({
        "feature": FEATURE_COLUMNS,
        "importance": rf_clf.feature_importances_
    }).sort_values("importance", ascending=False)

    print("\n=== Feature Importance ===")
    print(feature_importance)

    return rf_clf


def train_regressor(X, y_risk):
    """Train a Random Forest regressor for risk score prediction"""

    print("\n" + "="*50)
    print("Training Random Forest Regressor for Risk Score...")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_risk, test_size=0.2, random_state=42
    )

    rf_reg = RandomForestRegressor(
        n_estimators=100,
        max_depth=12,
        min_samples_split=10,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1
    )

    rf_reg.fit(X_train, y_train)

    # Evaluate
    y_pred = rf_reg.predict(X_test)

    print("\n=== Regression Results ===")
    print(f"Training R²: {rf_reg.score(X_train, y_train):.3f}")
    print(f"Test R²: {rf_reg.score(X_test, y_test):.3f}")
    print(f"RMSE: {np.sqrt(mean_squared_error(y_test, y_pred)):.3f}")

    return rf_reg


def save_models(rf_clf, rf_reg, scaler):
    """Save trained models to disk"""

    os.makedirs(os.path.dirname(SAVED_MODEL_PATH), exist_ok=True)

    # Save classifier
    clf_path = SAVED_MODEL_PATH.replace(".pkl", "_classifier.pkl")
    with open(clf_path, "wb") as f:
        pickle.dump(rf_clf, f)
    print(f"\nClassifier saved to: {clf_path}")

    # Save regressor
    reg_path = SAVED_MODEL_PATH.replace(".pkl", "_regressor.pkl")
    with open(reg_path, "wb") as f:
        pickle.dump(rf_reg, f)
    print(f"Regressor saved to: {reg_path}")

    # Save scaler
    with open(SCALER_PATH, "wb") as f:
        pickle.dump(scaler, f)
    print(f"Scaler saved to: {SCALER_PATH}")


def main():
    """Main training pipeline"""

    print("="*50)
    print("LEWS ML Model Training")
    print("="*50)

    # Generate training data
    generator = LandslideDataGenerator()
    features, labels, risk_scores = generator.generate_dataset(
        n_samples=10000,
        landslide_ratio=0.15
    )

    print(f"\nGenerated dataset:")
    print(f"  Samples: {len(features)}")
    print(f"  Features: {len(FEATURE_COLUMNS)}")
    print(f"  Landslide events: {labels.sum()} ({labels.sum()/len(labels)*100:.1f}%)")

    # Prepare features
    X = features[FEATURE_COLUMNS].values
    y = labels
    y_risk = risk_scores

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Train models
    rf_clf = train_classifier(X_scaled, y)
    rf_reg = train_regressor(X_scaled, y_risk)

    # Save models
    save_models(rf_clf, rf_reg, scaler)

    # Create a simple predictor test
    print("\n" + "="*50)
    print("=== Risk Prediction Test ===")

    # Test scenarios
    scenarios = {
        "Normal conditions": {
            "pore_pressure": 40,
            "displacement": 2,
            "rainfall_24h": 10,
            "soil_moisture": 25,
            "insar_velocity": -5,
            "insar_coherence": 0.85,
            "elevation": 800,
            "slope_angle": 20,
            "temperature": 25
        },
        "High risk (heavy rain)": {
            "pore_pressure": 180,
            "displacement": 25,
            "rainfall_24h": 180,
            "soil_moisture": 42,
            "insar_velocity": -55,
            "insar_coherence": 0.75,
            "elevation": 1000,
            "slope_angle": 35,
            "temperature": 22
        },
        "Medium risk": {
            "pore_pressure": 110,
            "displacement": 12,
            "rainfall_24h": 80,
            "soil_moisture": 32,
            "insar_velocity": -25,
            "insar_coherence": 0.80,
            "elevation": 900,
            "slope_angle": 28,
            "temperature": 24
        }
    }

    for name, scenario in scenarios.items():
        X_test = np.array([list(scenario.values())])
        X_test_scaled = scaler.transform(X_test)

        landslide_prob = rf_clf.predict_proba(X_test_scaled)[0, 1]
        risk_score = rf_reg.predict(X_test_scaled)[0]

        print(f"\n{name}:")
        print(f"  Landslide probability: {landslide_prob*100:.1f}%")
        print(f"  Risk score: {risk_score:.3f}")


if __name__ == "__main__":
    main()
