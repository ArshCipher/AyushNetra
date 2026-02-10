"""
Confidence Calibration and Uncertainty Quantification

Ensures model predictions are well-calibrated and provides uncertainty estimates.
"""

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.isotonic import IsotonicRegression
from scipy.special import softmax
from typing import Tuple, Optional, Dict
import torch
import torch.nn as nn


class ConfidenceCalibrator:
    """
    Calibrates model confidence scores using Platt scaling or isotonic regression.
    """
    
    def __init__(self, method: str = 'platt'):
        """
        Args:
            method: 'platt' for Platt scaling, 'isotonic' for isotonic regression
        """
        self.method = method
        self.calibrator = None
        
    def fit(
        self,
        predicted_probas: np.ndarray,
        true_labels: np.ndarray
    ):
        """
        Fit calibration model.
        
        Args:
            predicted_probas: Model's predicted probabilities
            true_labels: True binary labels (0/1)
        """
        if self.method == 'platt':
            # Platt scaling (logistic regression)
            from sklearn.linear_model import LogisticRegression
            
            self.calibrator = LogisticRegression()
            self.calibrator.fit(predicted_probas.reshape(-1, 1), true_labels)
        
        elif self.method == 'isotonic':
            # Isotonic regression
            self.calibrator = IsotonicRegression(out_of_bounds='clip')
            self.calibrator.fit(predicted_probas, true_labels)
        
        else:
            raise ValueError(f"Unknown calibration method: {self.method}")
    
    def calibrate(
        self,
        predicted_probas: np.ndarray
    ) -> np.ndarray:
        """
        Calibrate predicted probabilities.
        
        Args:
            predicted_probas: Uncalibrated probabilities
            
        Returns:
            calibrated_probas: Calibrated probabilities
        """
        if self.calibrator is None:
            raise ValueError("Calibrator not fitted. Call fit() first.")
        
        if self.method == 'platt':
            calibrated = self.calibrator.predict_proba(predicted_probas.reshape(-1, 1))[:, 1]
        else:
            calibrated = self.calibrator.predict(predicted_probas)
        
        return calibrated
    
    def evaluate_calibration(
        self,
        predicted_probas: np.ndarray,
        true_labels: np.ndarray,
        n_bins: int = 10
    ) -> Dict:
        """
        Evaluate calibration quality using Expected Calibration Error (ECE).
        
        Args:
            predicted_probas: Predicted probabilities
            true_labels: True labels
            n_bins: Number of bins for ECE
            
        Returns:
            metrics: Dict with ECE, MCE, and bin statistics
        """
        # Bin predictions
        bin_boundaries = np.linspace(0, 1, n_bins + 1)
        bin_lowers = bin_boundaries[:-1]
        bin_uppers = bin_boundaries[1:]
        
        ece = 0.0
        mce = 0.0
        bin_stats = []
        
        for bin_lower, bin_upper in zip(bin_lowers, bin_uppers):
            # Find predictions in bin
            in_bin = (predicted_probas >= bin_lower) & (predicted_probas < bin_upper)
            prop_in_bin = in_bin.mean()
            
            if prop_in_bin > 0:
                accuracy_in_bin = true_labels[in_bin].mean()
                avg_confidence_in_bin = predicted_probas[in_bin].mean()
                
                # ECE: average absolute difference
                ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin
                
                # MCE: max absolute difference
                mce = max(mce, np.abs(avg_confidence_in_bin - accuracy_in_bin))
                
                bin_stats.append({
                    'bin': f"[{bin_lower:.2f}, {bin_upper:.2f})",
                    'accuracy': float(accuracy_in_bin),
                    'confidence': float(avg_confidence_in_bin),
                    'count': int(in_bin.sum())
                })
        
        return {
            'expected_calibration_error': float(ece),
            'maximum_calibration_error': float(mce),
            'bin_statistics': bin_stats
        }


class UncertaintyEstimator:
    """
    Estimates prediction uncertainty using multiple methods.
    """
    
    def __init__(self, model: Optional[nn.Module] = None):
        """
        Args:
            model: PyTorch model (for MC Dropout)
        """
        self.model = model
    
    def mc_dropout_uncertainty(
        self,
        x: torch.Tensor,
        n_samples: int = 20,
        dropout_rate: float = 0.5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Estimate uncertainty using Monte Carlo Dropout.
        
        Args:
            x: Input tensor
            n_samples: Number of MC samples
            dropout_rate: Dropout rate during inference
            
        Returns:
            (mean_prediction, uncertainty)
        """
        if self.model is None:
            raise ValueError("Model not provided")
        
        # Enable dropout during inference
        self.model.train()
        
        predictions = []
        
        with torch.no_grad():
            for _ in range(n_samples):
                pred = self.model(x)
                predictions.append(pred.cpu().numpy())
        
        predictions = np.array(predictions)
        
        # Compute mean and std
        mean_pred = predictions.mean(axis=0)
        uncertainty = predictions.std(axis=0)  # Epistemic uncertainty
        
        # Switch back to eval mode
        self.model.eval()
        
        return mean_pred, uncertainty
    
    def ensemble_uncertainty(
        self,
        models: list,
        x: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Estimate uncertainty using model ensemble.
        
        Args:
            models: List of trained models
            x: Input data
            
        Returns:
            (mean_prediction, uncertainty)
        """
        predictions = []
        
        for model in models:
            if isinstance(model, nn.Module):
                model.eval()
                with torch.no_grad():
                    x_tensor = torch.FloatTensor(x)
                    pred = model(x_tensor).cpu().numpy()
            else:
                pred = model.predict(x)
            
            predictions.append(pred)
        
        predictions = np.array(predictions)
        
        mean_pred = predictions.mean(axis=0)
        uncertainty = predictions.std(axis=0)
        
        return mean_pred, uncertainty
    
    def entropy_uncertainty(
        self,
        probabilities: np.ndarray
    ) -> np.ndarray:
        """
        Compute predictive entropy as uncertainty measure.
        
        Args:
            probabilities: Predicted class probabilities [n_samples, n_classes]
            
        Returns:
            entropy: Uncertainty scores [n_samples]
        """
        # Entropy: -sum(p * log(p))
        entropy = -np.sum(probabilities * np.log(probabilities + 1e-10), axis=1)
        
        return entropy
    
    def confidence_interval(
        self,
        predictions: np.ndarray,
        confidence_level: float = 0.95
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute confidence intervals for predictions.
        
        Args:
            predictions: Array of predictions from multiple samples
            confidence_level: Confidence level (0-1)
            
        Returns:
            (lower_bound, upper_bound)
        """
        alpha = 1 - confidence_level
        
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        lower_bound = np.percentile(predictions, lower_percentile, axis=0)
        upper_bound = np.percentile(predictions, upper_percentile, axis=0)
        
        return lower_bound, upper_bound


class TreatmentConfidence:
    """
    Specialized confidence estimation for treatment recommendations.
    """
    
    def __init__(self):
        self.calibrator = ConfidenceCalibrator(method='platt')
        self.uncertainty_estimator = UncertaintyEstimator()
    
    def compute_recommendation_confidence(
        self,
        rl_q_values: np.ndarray,
        kg_support_score: float,
        safety_score: float,
        evidence_level: str
    ) -> Dict:
        """
        Compute comprehensive confidence for treatment recommendation.
        
        Factors:
        - RL agent Q-values (policy confidence)
        - Knowledge graph support (evidence strength)
        - Safety validation score
        - Evidence level from literature
        
        Args:
            rl_q_values: Q-values from RL agent
            kg_support_score: 0-1 score from KG
            safety_score: 0-1 safety score
            evidence_level: 'classical_text', 'clinical_trial', 'expert_consensus'
            
        Returns:
            confidence_report: Dict with overall confidence and breakdown
        """
        # Policy confidence from RL
        policy_entropy = self.uncertainty_estimator.entropy_uncertainty(
            softmax(rl_q_values.reshape(1, -1))
        )[0]
        policy_confidence = 1 - (policy_entropy / np.log(len(rl_q_values)))
        
        # Evidence level score
        evidence_scores = {
            'clinical_trial': 1.0,
            'classical_text': 0.8,
            'expert_consensus': 0.6,
            'case_report': 0.4
        }
        evidence_score = evidence_scores.get(evidence_level, 0.5)
        
        # Combined confidence (weighted average)
        overall_confidence = (
            0.30 * policy_confidence +
            0.25 * kg_support_score +
            0.25 * safety_score +
            0.20 * evidence_score
        )
        
        return {
            'overall_confidence': float(overall_confidence),
            'components': {
                'policy_confidence': float(policy_confidence),
                'knowledge_graph_support': float(kg_support_score),
                'safety_score': float(safety_score),
                'evidence_score': float(evidence_score)
            },
            'confidence_level': self._categorize_confidence(overall_confidence),
            'recommendation': self._get_confidence_recommendation(overall_confidence)
        }
    
    def _categorize_confidence(self, confidence: float) -> str:
        """Categorize confidence level"""
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.6:
            return "moderate"
        else:
            return "low"
    
    def _get_confidence_recommendation(self, confidence: float) -> str:
        """Get action recommendation based on confidence"""
        if confidence >= 0.8:
            return "Proceed with recommendation"
        elif confidence >= 0.6:
            return "Review with practitioner before implementation"
        else:
            return "Consider alternative treatments or gather more information"
