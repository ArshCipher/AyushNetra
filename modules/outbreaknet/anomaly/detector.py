"""
Anomaly Detection for Disease Outbreak Early Warning
Ensemble of Isolation Forest + CUSUM
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from pydantic import BaseModel
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


class AnomalyResult(BaseModel):
    """Anomaly detection result"""
    timestamp: str
    disease: str
    location: str
    current_count: int
    expected_count: float
    anomaly_score: float
    is_anomaly: bool
    alert_level: str  # normal, warning, critical
    confidence: float


class AnomalyDetector:
    """
    Ensemble anomaly detector for disease surge detection
    
    Combines:
    1. Isolation Forest (unsupervised)
    2. CUSUM (statistical process control)
    
    No training needed - fits on historical baseline
    """
    
    def __init__(
        self,
        contamination: float = 0.05,  # Expected % of anomalies
        cusum_threshold: float = 5.0,  # CUSUM detection threshold
        cusum_drift: float = 0.5,     # CUSUM drift parameter
        ensemble_weight_if: float = 0.6,
        ensemble_weight_cusum: float = 0.4,
    ):
        """
        Initialize anomaly detector
        
        Args:
            contamination: Expected proportion of outliers
            cusum_threshold: CUSUM threshold for alarm
            cusum_drift: CUSUM drift parameter
            ensemble_weight_if: Weight for Isolation Forest score
            ensemble_weight_cusum: Weight for CUSUM score
        """
        self.contamination = contamination
        self.cusum_threshold = cusum_threshold
        self.cusum_drift = cusum_drift
        self.w_if = ensemble_weight_if
        self.w_cusum = ensemble_weight_cusum
        
        # Models (fitted per disease-location)
        self.isolation_forests: Dict[str, IsolationForest] = {}
        self.scalers: Dict[str, StandardScaler] = {}
        self.baselines: Dict[str, Dict] = {}
        
        logger.info("Anomaly detector initialized")
    
    def fit_baseline(
        self,
        historical_data: pd.DataFrame,
        disease_col: str = "disease",
        location_col: str = "location",
        count_col: str = "count",
        date_col: str = "date",
    ):
        """
        Fit detector on historical baseline data
        
        Args:
            historical_data: DataFrame with columns [date, disease, location, count]
            disease_col: Column name for disease
            location_col: Column name for location
            count_col: Column name for case count
            date_col: Column name for date
        """
        logger.info("Fitting anomaly detector on historical baseline...")
        
        # Group by disease-location
        for (disease, location), group in historical_data.groupby([disease_col, location_col]):
            key = f"{disease}_{location}"
            
            # Prepare features
            # Simple: just case count, day of week, month
            group = group.copy()
            group[date_col] = pd.to_datetime(group[date_col])
            group = group.sort_values(date_col)
            
            features = self._extract_features(group, count_col, date_col)
            
            if len(features) < 30:  # Need minimum data
                logger.warning(f"Insufficient data for {key}: {len(features)} samples")
                continue
            
            # Fit scaler
            scaler = StandardScaler()
            features_scaled = scaler.fit_transform(features)
            
            # Fit Isolation Forest
            iso_forest = IsolationForest(
                contamination=self.contamination,
                random_state=42,
                n_estimators=100,
            )
            iso_forest.fit(features_scaled)
            
            # Store baseline statistics for CUSUM
            baseline_mean = group[count_col].mean()
            baseline_std = group[count_col].std()
            
            self.isolation_forests[key] = iso_forest
            self.scalers[key] = scaler
            self.baselines[key] = {
                "mean": baseline_mean,
                "std": baseline_std,
                "count_mean": baseline_mean,
                "count_std": baseline_std,
            }
            
            logger.info(
                f"Fitted {key}: mean={baseline_mean:.1f}, std={baseline_std:.1f}"
            )
        
        logger.info(f"Baseline fitted for {len(self.baselines)} disease-location pairs")
    
    def _extract_features(
        self,
        data: pd.DataFrame,
        count_col: str,
        date_col: str,
    ) -> np.ndarray:
        """Extract features from time series"""
        features = []
        
        for idx, row in data.iterrows():
            feat = [
                row[count_col],
                row[date_col].dayofweek,  # 0-6
                row[date_col].month,      # 1-12
                row[date_col].day,        # 1-31
            ]
            features.append(feat)
        
        return np.array(features)
    
    def detect(
        self,
        current_data: pd.DataFrame,
        disease_col: str = "disease",
        location_col: str = "location",
        count_col: str = "count",
        date_col: str = "date",
    ) -> List[AnomalyResult]:
        """
        Detect anomalies in current data
        
        Args:
            current_data: DataFrame with current observations
            disease_col: Disease column name
            location_col: Location column name
            count_col: Count column name
            date_col: Date column name
        
        Returns:
            List of anomaly results
        """
        results = []
        
        for _, row in current_data.iterrows():
            disease = row[disease_col]
            location = row[location_col]
            count = row[count_col]
            date = row[date_col]
            
            key = f"{disease}_{location}"
            
            if key not in self.baselines:
                logger.warning(f"No baseline for {key}, skipping")
                continue
            
            # Compute anomaly scores
            if_score = self._isolation_forest_score(key, count, date)
            cusum_score = self._cusum_score(key, count)
            
            # Ensemble score
            ensemble_score = self.w_if * if_score + self.w_cusum * cusum_score
            
            # Determine if anomaly
            is_anomaly = ensemble_score > 0.5
            
            # Alert level
            if ensemble_score > 0.8:
                alert_level = "critical"
            elif ensemble_score > 0.5:
                alert_level = "warning"
            else:
                alert_level = "normal"
            
            # Expected count from baseline
            expected_count = self.baselines[key]["mean"]
            
            result = AnomalyResult(
                timestamp=str(date),
                disease=disease,
                location=location,
                current_count=int(count),
                expected_count=float(expected_count),
                anomaly_score=float(ensemble_score),
                is_anomaly=is_anomaly,
                alert_level=alert_level,
                confidence=float(max(if_score, cusum_score)),
            )
            
            results.append(result)
        
        return results
    
    def _isolation_forest_score(self, key: str, count: float, date) -> float:
        """Compute Isolation Forest anomaly score"""
        if key not in self.isolation_forests:
            return 0.0
        
        # Extract features
        features = np.array([[
            count,
            pd.to_datetime(date).dayofweek,
            pd.to_datetime(date).month,
            pd.to_datetime(date).day,
        ]])
        
        # Scale
        features_scaled = self.scalers[key].transform(features)
        
        # Predict (-1 = anomaly, 1 = normal)
        prediction = self.isolation_forests[key].predict(features_scaled)[0]
        
        # Get anomaly score (lower = more anomalous)
        anomaly_score = self.isolation_forests[key].score_samples(features_scaled)[0]
        
        # Normalize to [0, 1] where 1 = high anomaly
        normalized_score = 1.0 if prediction == -1 else max(0, -anomaly_score)
        
        return min(1.0, normalized_score)
    
    def _cusum_score(self, key: str, count: float) -> float:
        """Compute CUSUM anomaly score"""
        baseline = self.baselines[key]
        
        # Standardized difference
        z = (count - baseline["mean"]) / max(baseline["std"], 1.0)
        
        # CUSUM for detecting upward shift
        cusum_plus = max(0, z - self.cusum_drift)
        
        # Normalize to [0, 1]
        score = min(1.0, cusum_plus / self.cusum_threshold)
        
        return score


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Example usage
    # Generate synthetic historical data
    dates = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    historical_data = pd.DataFrame({
        "date": dates,
        "disease": ["Ashmari"] * len(dates),
        "location": ["Delhi"] * len(dates),
        "count": np.random.poisson(20, len(dates)),  # Average 20 cases/day
    })
    
    # Fit detector
    detector = AnomalyDetector()
    detector.fit_baseline(historical_data)
    
    # Test with anomaly
    current_data = pd.DataFrame({
        "date": ["2024-01-15"],
        "disease": ["Ashmari"],
        "location": ["Delhi"],
        "count": [50],  # Spike!
    })
    
    results = detector.detect(current_data)
    
    for result in results:
        print(f"\n{result.disease} in {result.location}:")
        print(f"  Current: {result.current_count} | Expected: {result.expected_count:.1f}")
        print(f"  Anomaly Score: {result.anomaly_score:.2f}")
        print(f"  Alert Level: {result.alert_level}")
