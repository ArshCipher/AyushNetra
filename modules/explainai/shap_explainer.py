"""
SHAP-based Model Explainer

Generates explanations for all AyushNetra AI models using SHAP values.
"""

import shap
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Callable
import matplotlib.pyplot as plt
from pathlib import Path


class ModelExplainer:
    """
    Universal explainer for AyushNetra models using SHAP.
    """
    
    def __init__(
        self,
        model,
        model_type: str,  # 'tree', 'deep', 'linear', 'kernel'
        feature_names: Optional[List[str]] = None
    ):
        """
        Args:
            model: Trained model to explain
            model_type: Type of explainer to use
            feature_names: Names of input features
        """
        self.model = model
        self.model_type = model_type
        self.feature_names = feature_names
        self.explainer = None
        
    def initialize_explainer(
        self,
        background_data: np.ndarray,
        **kwargs
    ):
        """
        Initialize SHAP explainer with background data.
        
        Args:
            background_data: Representative sample for baseline
            **kwargs: Additional arguments for explainer
        """
        if self.model_type == 'tree':
            # For RandomForest, XGBoost, etc.
            self.explainer = shap.TreeExplainer(
                self.model,
                data=background_data,
                **kwargs
            )
        
        elif self.model_type == 'deep':
            # For neural networks
            self.explainer = shap.DeepExplainer(
                self.model,
                background_data,
                **kwargs
            )
        
        elif self.model_type == 'linear':
            # For linear models
            self.explainer = shap.LinearExplainer(
                self.model,
                background_data,
                **kwargs
            )
        
        elif self.model_type == 'kernel':
            # Model-agnostic kernel SHAP
            self.explainer = shap.KernelExplainer(
                self.model.predict,
                background_data,
                **kwargs
            )
        
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
    
    def explain_instance(
        self,
        instance: np.ndarray,
        show_plot: bool = False
    ) -> Dict:
        """
        Explain single prediction.
        
        Args:
            instance: Input instance to explain
            show_plot: Whether to display visualization
            
        Returns:
            explanation: Dict with SHAP values and metadata
        """
        if self.explainer is None:
            raise ValueError("Explainer not initialized. Call initialize_explainer() first.")
        
        # Compute SHAP values
        shap_values = self.explainer.shap_values(instance)
        
        # Get base value (expected value)
        base_value = self.explainer.expected_value
        
        # Format explanation
        if isinstance(shap_values, list):
            # Multi-class case
            shap_values = shap_values[0]  # Take first class for now
        
        explanation = {
            'shap_values': shap_values.tolist() if isinstance(shap_values, np.ndarray) else shap_values,
            'base_value': float(base_value) if np.isscalar(base_value) else base_value.tolist(),
            'feature_values': instance.tolist() if isinstance(instance, np.ndarray) else instance,
            'feature_names': self.feature_names,
            'top_features': self._get_top_features(shap_values, instance, top_k=5)
        }
        
        if show_plot:
            self._plot_explanation(shap_values, instance)
        
        return explanation
    
    def _get_top_features(
        self,
        shap_values: np.ndarray,
        instance: np.ndarray,
        top_k: int = 5
    ) -> List[Dict]:
        """Get top contributing features"""
        # Get absolute SHAP values
        abs_shap = np.abs(shap_values)
        
        # Get top k indices
        top_indices = np.argsort(abs_shap)[-top_k:][::-1]
        
        top_features = []
        for idx in top_indices:
            feature_name = self.feature_names[idx] if self.feature_names else f"Feature_{idx}"
            
            top_features.append({
                'feature': feature_name,
                'shap_value': float(shap_values[idx]),
                'feature_value': float(instance[idx]),
                'contribution': float(abs_shap[idx])
            })
        
        return top_features
    
    def _plot_explanation(
        self,
        shap_values: np.ndarray,
        instance: np.ndarray
    ):
        """Plot SHAP explanation"""
        shap.force_plot(
            self.explainer.expected_value,
            shap_values,
            instance,
            feature_names=self.feature_names,
            matplotlib=True
        )
        plt.show()
    
    def explain_dataset(
        self,
        dataset: np.ndarray,
        save_path: Optional[str] = None
    ) -> shap.Explanation:
        """
        Explain entire dataset.
        
        Args:
            dataset: Input dataset
            save_path: Path to save summary plot
            
        Returns:
            SHAP Explanation object
        """
        shap_values = self.explainer.shap_values(dataset)
        
        # Create summary plot
        shap.summary_plot(
            shap_values,
            dataset,
            feature_names=self.feature_names,
            show=False
        )
        
        if save_path:
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(save_path, bbox_inches='tight', dpi=300)
        
        plt.close()
        
        return shap.Explanation(
            values=shap_values,
            base_values=self.explainer.expected_value,
            data=dataset,
            feature_names=self.feature_names
        )


def generate_shap_explanation(
    model,
    instance: np.ndarray,
    background_data: np.ndarray,
    feature_names: List[str],
    model_type: str = 'kernel'
) -> Dict:
    """
    Convenience function to generate SHAP explanation.
    
    Args:
        model: Trained model
        instance: Instance to explain
        background_data: Background dataset
        feature_names: Feature names
        model_type: Type of model
        
    Returns:
        explanation: Dict with SHAP values
    """
    explainer = ModelExplainer(
        model=model,
        model_type=model_type,
        feature_names=feature_names
    )
    
    explainer.initialize_explainer(background_data)
    
    return explainer.explain_instance(instance)


# Specialized explainers for AyushNetra modules

class NERExplainer(ModelExplainer):
    """SHAP explainer for NER model"""
    
    def explain_entity_prediction(
        self,
        text: str,
        tokens: List[str],
        predictions: List[str]
    ) -> Dict:
        """
        Explain why specific entities were recognized.
        
        Args:
            text: Input text
            tokens: Tokenized text
            predictions: Predicted entity labels
            
        Returns:
            explanation: Token-level explanations
        """
        # Get token embeddings (would be from NER model)
        # This is a simplified version
        
        token_explanations = []
        for i, (token, pred) in enumerate(zip(tokens, predictions)):
            if pred != 'O':  # Not 'Outside' label
                token_explanations.append({
                    'token': token,
                    'entity_type': pred,
                    'position': i,
                    'context_window': tokens[max(0, i-2):min(len(tokens), i+3)]
                })
        
        return {
            'text': text,
            'entities_found': len(token_explanations),
            'entity_explanations': token_explanations
        }


class OutbreakExplainer(ModelExplainer):
    """SHAP explainer for outbreak prediction models"""
    
    def explain_forecast(
        self,
        location: str,
        features: np.ndarray,
        forecast: np.ndarray,
        historical_data: pd.DataFrame
    ) -> Dict:
        """
        Explain outbreak forecast for a location.
        
        Args:
            location: Location name
            features: Feature vector used
            forecast: Predicted values
            historical_data: Historical context
            
        Returns:
            explanation: Forecast explanation
        """
        # Get SHAP explanation
        shap_explanation = self.explain_instance(features)
        
        # Add outbreak-specific context
        return {
            'location': location,
            'forecast_values': forecast.tolist(),
            'shap_explanation': shap_explanation,
            'historical_baseline': float(historical_data['count'].mean()),
            'current_vs_baseline': f"{((forecast.mean() / historical_data['count'].mean() - 1) * 100):.1f}%",
            'risk_level': 'high' if forecast.mean() > historical_data['count'].mean() * 1.5 else 'normal'
        }


class TreatmentExplainer(ModelExplainer):
    """SHAP explainer for treatment recommendation"""
    
    def explain_recommendation(
        self,
        patient_state: np.ndarray,
        recommended_herbs: List[str],
        confidence: float
    ) -> Dict:
        """
        Explain why specific treatment was recommended.
        
        Args:
            patient_state: Patient feature vector
            recommended_herbs: Recommended herbs
            confidence: Recommendation confidence
            
        Returns:
            explanation: Treatment explanation
        """
        # Get SHAP explanation
        shap_explanation = self.explain_instance(patient_state)
        
        # Interpret top features for treatment
        feature_interpretations = []
        for feature_data in shap_explanation['top_features']:
            interpretation = self._interpret_feature_for_treatment(feature_data)
            feature_interpretations.append(interpretation)
        
        return {
            'recommended_herbs': recommended_herbs,
            'confidence': confidence,
            'key_factors': feature_interpretations,
            'shap_values': shap_explanation,
            'explanation_text': self._generate_explanation_text(
                feature_interpretations,
                recommended_herbs
            )
        }
    
    def _interpret_feature_for_treatment(self, feature_data: Dict) -> str:
        """Interpret feature contribution in treatment context"""
        feature = feature_data['feature']
        shap_val = feature_data['shap_value']
        
        if shap_val > 0:
            direction = "strongly supported"
        else:
            direction = "contraindicated"
        
        return f"{feature} {direction} this treatment (impact: {abs(shap_val):.3f})"
    
    def _generate_explanation_text(
        self,
        interpretations: List[str],
        herbs: List[str]
    ) -> str:
        """Generate human-readable explanation"""
        text = f"Recommended herbs: {', '.join(herbs)}.\n\n"
        text += "Key factors:\n"
        for i, interp in enumerate(interpretations, 1):
            text += f"{i}. {interp}\n"
        
        return text
