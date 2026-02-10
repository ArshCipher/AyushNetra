"""
Data and Model Drift Detection

Monitors for:
- Data drift (input distribution changes)
- Concept drift (input-output relationship changes)
- Model performance degradation
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from scipy.stats import ks_2samp, chi2_contingency
from evidently.report import Report
from evidently.metric_preset import DataDriftPreset, TargetDriftPreset
from evidently.metrics import *
import json
from pathlib import Path
from datetime import datetime


class DriftDetector:
    """
    Detects data and concept drift using statistical tests.
    """
    
    def __init__(
        self,
        reference_data: pd.DataFrame,
        feature_names: List[str],
        target_name: Optional[str] = None,
        drift_threshold: float = 0.05
    ):
        """
        Args:
            reference_data: Reference/baseline dataset
            feature_names: List of feature column names
            target_name: Target column name (optional)
            drift_threshold: p-value threshold for drift detection
        """
        self.reference_data = reference_data
        self.feature_names = feature_names
        self.target_name = target_name
        self.drift_threshold = drift_threshold
        
        # Compute reference statistics
        self.reference_stats = self._compute_statistics(reference_data)
    
    def _compute_statistics(self, data: pd.DataFrame) -> Dict:
        """Compute summary statistics for data"""
        stats = {}
        
        for feature in self.feature_names:
            if data[feature].dtype in [np.float64, np.float32, np.int64, np.int32]:
                # Numerical feature
                stats[feature] = {
                    'type': 'numerical',
                    'mean': float(data[feature].mean()),
                    'std': float(data[feature].std()),
                    'min': float(data[feature].min()),
                    'max': float(data[feature].max()),
                    'median': float(data[feature].median())
                }
            else:
                # Categorical feature
                value_counts = data[feature].value_counts()
                stats[feature] = {
                    'type': 'categorical',
                    'categories': value_counts.index.tolist(),
                    'frequencies': value_counts.values.tolist()
                }
        
        return stats
    
    def detect_feature_drift(
        self,
        current_data: pd.DataFrame,
        method: str = 'ks'  # 'ks', 'psi', 'chisquare'
    ) -> Dict:
        """
        Detect drift in individual features.
        
        Args:
            current_data: Current production data
            method: Statistical test to use
            
        Returns:
            drift_report: Dict with drift detection results
        """
        drift_results = {}
        
        for feature in self.feature_names:
            if feature not in current_data.columns:
                continue
            
            ref_values = self.reference_data[feature].dropna()
            cur_values = current_data[feature].dropna()
            
            if self.reference_stats[feature]['type'] == 'numerical':
                # Kolmogorov-Smirnov test for numerical features
                if method == 'ks':
                    statistic, p_value = ks_2samp(ref_values, cur_values)
                    
                    drift_results[feature] = {
                        'drift_detected': p_value < self.drift_threshold,
                        'p_value': float(p_value),
                        'statistic': float(statistic),
                        'method': 'Kolmogorov-Smirnov',
                        'drift_score': float(statistic)
                    }
                
                elif method == 'psi':
                    # Population Stability Index
                    psi_score = self._compute_psi(ref_values, cur_values)
                    
                    drift_results[feature] = {
                        'drift_detected': psi_score > 0.2,  # PSI threshold
                        'psi_score': float(psi_score),
                        'method': 'Population Stability Index',
                        'drift_score': float(psi_score)
                    }
            
            else:
                # Chi-square test for categorical features
                # Create contingency table
                ref_counts = ref_values.value_counts()
                cur_counts = cur_values.value_counts()
                
                all_categories = set(ref_counts.index) | set(cur_counts.index)
                
                ref_freq = [ref_counts.get(cat, 0) for cat in all_categories]
                cur_freq = [cur_counts.get(cat, 0) for cat in all_categories]
                
                contingency_table = np.array([ref_freq, cur_freq])
                
                chi2, p_value, dof, expected = chi2_contingency(contingency_table)
                
                drift_results[feature] = {
                    'drift_detected': p_value < self.drift_threshold,
                    'p_value': float(p_value),
                    'chi2_statistic': float(chi2),
                    'method': 'Chi-square',
                    'drift_score': float(chi2)
                }
        
        # Overall drift assessment
        drifted_features = [f for f, result in drift_results.items() if result['drift_detected']]
        
        overall_report = {
            'drift_detected': len(drifted_features) > 0,
            'drifted_features': drifted_features,
            'drift_percentage': len(drifted_features) / len(self.feature_names) * 100,
            'feature_results': drift_results,
            'timestamp': datetime.now().isoformat()
        }
        
        return overall_report
    
    def _compute_psi(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        bins: int = 10
    ) -> float:
        """
        Compute Population Stability Index.
        
        PSI = sum((current_% - reference_%) * ln(current_% / reference_%))
        
        Interpretation:
        - PSI < 0.1: No significant shift
        - 0.1 <= PSI < 0.2: Moderate shift
        - PSI >= 0.2: Significant shift
        """
        # Create bins
        _, bin_edges = np.histogram(reference, bins=bins)
        
        # Compute distributions
        ref_dist, _ = np.histogram(reference, bins=bin_edges)
        cur_dist, _ = np.histogram(current, bins=bin_edges)
        
        # Normalize to percentages
        ref_dist = ref_dist / len(reference) + 1e-10
        cur_dist = cur_dist / len(current) + 1e-10
        
        # Compute PSI
        psi = np.sum((cur_dist - ref_dist) * np.log(cur_dist / ref_dist))
        
        return psi
    
    def detect_concept_drift(
        self,
        current_data: pd.DataFrame,
        current_predictions: np.ndarray,
        current_actuals: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Detect concept drift (change in input-output relationship).
        
        Args:
            current_data: Current input data
            current_predictions: Model predictions
            current_actuals: Actual target values (if available)
            
        Returns:
            concept_drift_report: Dict with drift results
        """
        report = {
            'concept_drift_detected': False,
            'evidence': []
        }
        
        # Check if target distribution has shifted
        if self.target_name and self.target_name in current_data.columns:
            ref_targets = self.reference_data[self.target_name]
            cur_targets = current_data[self.target_name]
            
            statistic, p_value = ks_2samp(ref_targets, cur_targets)
            
            if p_value < self.drift_threshold:
                report['concept_drift_detected'] = True
                report['evidence'].append({
                    'type': 'target_distribution_shift',
                    'p_value': float(p_value),
                    'description': 'Target variable distribution has changed significantly'
                })
        
        # Check prediction-actual correlation (if actuals available)
        if current_actuals is not None:
            correlation = np.corrcoef(current_predictions, current_actuals)[0, 1]
            
            if correlation < 0.5:  # Low correlation threshold
                report['concept_drift_detected'] = True
                report['evidence'].append({
                    'type': 'prediction_degradation',
                    'correlation': float(correlation),
                    'description': 'Model predictions poorly correlate with actual values'
                })
        
        return report


class ModelMonitor:
    """
    Comprehensive model monitoring using Evidently AI.
    """
    
    def __init__(
        self,
        reference_data: pd.DataFrame,
        model_name: str,
        output_dir: str = "monitoring_reports"
    ):
        """
        Args:
            reference_data: Reference dataset with predictions
            model_name: Name of model being monitored
            output_dir: Directory to save reports
        """
        self.reference_data = reference_data
        self.model_name = model_name
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_drift_report(
        self,
        current_data: pd.DataFrame,
        save_html: bool = True
    ) -> Dict:
        """
        Generate comprehensive drift report using Evidently.
        
        Args:
            current_data: Current production data
            save_html: Whether to save HTML report
            
        Returns:
            report_summary: Dict with key findings
        """
        # Create Evidently report
        report = Report(metrics=[
            DataDriftPreset(),
        ])
        
        report.run(
            reference_data=self.reference_data,
            current_data=current_data
        )
        
        # Save HTML report
        if save_html:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            html_path = self.output_dir / f"{self.model_name}_drift_{timestamp}.html"
            report.save_html(str(html_path))
        
        # Extract summary
        report_dict = report.as_dict()
        
        summary = {
            'model_name': self.model_name,
            'timestamp': datetime.now().isoformat(),
            'dataset_drift_detected': report_dict['metrics'][0]['result']['dataset_drift'],
            'number_of_drifted_columns': report_dict['metrics'][0]['result']['number_of_drifted_columns'],
            'share_of_drifted_columns': report_dict['metrics'][0]['result']['share_of_drifted_columns']
        }
        
        return summary
    
    def monitor_model_performance(
        self,
        current_data: pd.DataFrame,
        prediction_column: str,
        target_column: str,
        save_html: bool = True
    ) -> Dict:
        """
        Monitor model performance metrics.
        
        Args:
            current_data: Current data with predictions and actuals
            prediction_column: Column name for predictions
            target_column: Column name for targets
            save_html: Save HTML report
            
        Returns:
            performance_summary: Dict with metrics
        """
        from evidently.metrics import RegressionQualityMetric, RegressionErrorPlot
        
        report = Report(metrics=[
            RegressionQualityMetric(),
            RegressionErrorPlot()
        ])
        
        # Add prediction and target columns to reference data if not present
        ref_data = self.reference_data.copy()
        cur_data = current_data.copy()
        
        report.run(
            reference_data=ref_data,
            current_data=cur_data
        )
        
        if save_html:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            html_path = self.output_dir / f"{self.model_name}_performance_{timestamp}.html"
            report.save_html(str(html_path))
        
        report_dict = report.as_dict()
        
        # Extract key metrics
        quality_metrics = report_dict['metrics'][0]['result']['current']
        
        summary = {
            'model_name': self.model_name,
            'timestamp': datetime.now().isoformat(),
            'mae': quality_metrics.get('mean_abs_error'),
            'rmse': quality_metrics.get('rmse'),
            'r2_score': quality_metrics.get('r2_score'),
            'mape': quality_metrics.get('mean_abs_perc_error')
        }
        
        return summary
    
    def create_monitoring_dashboard(
        self,
        current_data: pd.DataFrame,
        prediction_column: str,
        target_column: Optional[str] = None
    ):
        """
        Create comprehensive monitoring dashboard.
        
        Combines:
        - Data drift detection
        - Model performance metrics
        - Target drift (if available)
        - Prediction distribution
        """
        metrics = [
            DataDriftPreset(),
        ]
        
        if target_column:
            metrics.append(TargetDriftPreset())
        
        report = Report(metrics=metrics)
        
        report.run(
            reference_data=self.reference_data,
            current_data=current_data
        )
        
        # Save comprehensive dashboard
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dashboard_path = self.output_dir / f"{self.model_name}_dashboard_{timestamp}.html"
        report.save_html(str(dashboard_path))
        
        print(f"Dashboard saved to: {dashboard_path}")
        
        return str(dashboard_path)


class AlertSystem:
    """
    Alerting system for drift and performance degradation.
    """
    
    def __init__(
        self,
        drift_threshold: float = 0.2,
        performance_threshold: float = 0.15
    ):
        """
        Args:
            drift_threshold: PSI/KS threshold for drift alerts
            performance_threshold: Performance degradation threshold
        """
        self.drift_threshold = drift_threshold
        self.performance_threshold = performance_threshold
        self.alerts = []
    
    def check_and_alert(
        self,
        drift_report: Dict,
        performance_metrics: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Check for alert conditions and generate alerts.
        
        Args:
            drift_report: Drift detection report
            performance_metrics: Performance metrics
            
        Returns:
            alerts: List of alert dicts
        """
        alerts = []
        
        # Check for drift
        if drift_report.get('drift_detected'):
            drift_percentage = drift_report.get('drift_percentage', 0)
            
            if drift_percentage > 30:
                severity = 'CRITICAL'
            elif drift_percentage > 15:
                severity = 'WARNING'
            else:
                severity = 'INFO'
            
            alerts.append({
                'type': 'DATA_DRIFT',
                'severity': severity,
                'message': f"Data drift detected in {drift_percentage:.1f}% of features",
                'details': drift_report.get('drifted_features', []),
                'timestamp': datetime.now().isoformat(),
                'action_required': severity == 'CRITICAL'
            })
        
        # Check performance degradation
        if performance_metrics:
            # Compare with baseline (would need historical metrics)
            # This is simplified
            if performance_metrics.get('rmse', 0) > 0.3:
                alerts.append({
                    'type': 'PERFORMANCE_DEGRADATION',
                    'severity': 'WARNING',
                    'message': f"Model RMSE above threshold: {performance_metrics['rmse']:.3f}",
                    'details': performance_metrics,
                    'timestamp': datetime.now().isoformat(),
                    'action_required': True
                })
        
        self.alerts.extend(alerts)
        
        return alerts
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """Get alerts from last N hours"""
        cutoff = datetime.now().timestamp() - (hours * 3600)
        
        recent = [
            alert for alert in self.alerts
            if datetime.fromisoformat(alert['timestamp']).timestamp() > cutoff
        ]
        
        return recent
