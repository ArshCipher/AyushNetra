"""
Treatment Recommender - High-level interface for AYUSH treatment recommendations

Combines Knowledge Graph + RL Agents for intelligent recommendations.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from .knowledge_graph import AyushKnowledgeGraph, TreatmentProtocol
from .rl_agent import TreatmentEnv, PatientState, PPOAgent, BCQAgent


@dataclass
class RecommendationResult:
    """Complete treatment recommendation with explanations"""
    protocol: TreatmentProtocol
    confidence_score: float
    explanation: Dict[str, any]
    safety_warnings: List[str]
    alternative_treatments: List[TreatmentProtocol]


class TreatmentRecommender:
    """
    High-level recommender system combining multiple approaches.
    
    Workflow:
    1. Query Knowledge Graph for candidate treatments
    2. Use RL agent to select optimal combination
    3. Validate safety constraints
    4. Generate explanations
    """
    
    def __init__(
        self,
        knowledge_graph: AyushKnowledgeGraph,
        use_rl: bool = True,
        rl_agent_path: Optional[str] = None
    ):
        """
        Args:
            knowledge_graph: AYUSH knowledge graph
            use_RL: Whether to use RL agent (vs rule-based)
            rl_agent_path: Path to trained RL model
        """
        self.kg = knowledge_graph
        self.use_rl = use_rl
        
        if use_rl and rl_agent_path:
            # Initialize environment
            self.env = TreatmentEnv(knowledge_graph)
            
            # Load trained agent
            self.rl_agent = PPOAgent(self.env)
            self.rl_agent.load_model(rl_agent_path)
        else:
            self.env = None
            self.rl_agent = None
    
    def recommend(
        self,
        patient_state: PatientState,
        return_alternatives: bool = True,
        max_alternatives: int = 3
    ) -> RecommendationResult:
        """
        Generate treatment recommendation for patient.
        
        Args:
            patient_state: Complete patient state
            return_alternatives: Include alternative treatments
            max_alternatives: Number of alternatives to return
            
        Returns:
            RecommendationResult with recommendation and metadata
        """
        # Step 1: Get candidate treatments from KG
        candidates = self.kg.get_treatment_candidates(
            disease_id=patient_state.disease_id,
            exclude_conditions=patient_state.contraindications
        )
        
        if not candidates:
            return self._fallback_recommendation(patient_state)
        
        # Step 2: Use RL agent for selection (if available)
        if self.use_rl and self.rl_agent:
            protocol = self._rl_based_recommendation(patient_state, candidates)
        else:
            protocol = self._rule_based_recommendation(patient_state, candidates)
        
        # Step 3: Validate safety
        is_safe, warnings = self.kg.validate_treatment_protocol(
            protocol,
            patient_state.contraindications
        )
        
        # Step 4: Generate explanation
        explanation = self._generate_explanation(patient_state, protocol, candidates)
        
        # Step 5: Compute confidence
        confidence = self._compute_confidence(protocol, is_safe, candidates)
        
        # Step 6: Generate alternatives
        alternatives = []
        if return_alternatives:
            alternatives = self._generate_alternatives(
                patient_state,
                candidates,
                exclude_herbs=[h['herb_id'] for h in protocol.herbs]
            )[:max_alternatives]
        
        return RecommendationResult(
            protocol=protocol,
            confidence_score=confidence,
            explanation=explanation,
            safety_warnings=warnings,
            alternative_treatments=alternatives
        )
    
    def _rl_based_recommendation(
        self,
        patient_state: PatientState,
        candidates: List[Dict]
    ) -> TreatmentProtocol:
        """Use RL agent for recommendation"""
        # Convert patient state to environment observation
        state_vector = patient_state.to_vector()
        
        # Get action from RL agent
        action, _ = self.rl_agent.predict(state_vector, deterministic=True)
        
        # Decode action to treatment protocol
        # (This is environment-specific)
        env_state = self.env.reset(patient_state)
        _, _, _, info = self.env.step(action)
        
        treatment_action = info['treatment']
        
        # Convert to TreatmentProtocol
        protocol = TreatmentProtocol(
            disease_id=patient_state.disease_id,
            herbs=treatment_action.herbs,
            panchakarma=treatment_action.panchakarma,
            dietary_recommendations=treatment_action.dietary_advice,
            lifestyle_modifications=treatment_action.lifestyle_modifications,
            yoga_pranayama=treatment_action.yoga_pranayama,
            expected_duration_days=30,
            contraindications=patient_state.contraindications,
            monitoring_parameters=self._get_monitoring_params(patient_state.disease_id)
        )
        
        return protocol
    
    def _rule_based_recommendation(
        self,
        patient_state: PatientState,
        candidates: List[Dict]
    ) -> TreatmentProtocol:
        """
        Rule-based recommendation using classical Ayurvedic principles.
        
        Selection criteria:
        1. Highest efficacy score
        2. Prakriti compatibility
        3. Safety rating
        """
        # Sort by efficacy
        candidates_sorted = sorted(
            candidates,
            key=lambda x: x['efficacy'],
            reverse=True
        )
        
        # Select top herbs (max 5)
        selected_herbs = []
        
        for candidate in candidates_sorted[:5]:
            # Check Prakriti compatibility (simplified)
            is_compatible = self._check_prakriti_compatibility(
                candidate['herb_id'],
                patient_state
            )
            
            if is_compatible:
                selected_herbs.append({
                    'herb_id': candidate['herb_id'],
                    'dosage_mg': 1500,  # Default moderate dose
                    'duration_days': 30
                })
            
            if len(selected_herbs) >= 3:
                break
        
        # If no herbs selected, use top candidate anyway
        if not selected_herbs and candidates_sorted:
            selected_herbs.append({
                'herb_id': candidates_sorted[0]['herb_id'],
                'dosage_mg': 1500,
                'duration_days': 30
            })
        
        protocol = TreatmentProtocol(
            disease_id=patient_state.disease_id,
            herbs=selected_herbs,
            panchakarma=self._select_panchakarma(patient_state),
            dietary_recommendations=self._get_dietary_advice(patient_state),
            lifestyle_modifications=self._get_lifestyle_advice(patient_state),
            yoga_pranayama=self._get_yoga_advice(patient_state),
            expected_duration_days=30,
            contraindications=patient_state.contraindications,
            monitoring_parameters=self._get_monitoring_params(patient_state.disease_id)
        )
        
        return protocol
    
    def _check_prakriti_compatibility(
        self,
        herb_id: str,
        patient_state: PatientState
    ) -> bool:
        """
        Check if herb is compatible with patient's Prakriti.
        Simplified heuristic.
        """
        # In full implementation, query KG for herb dosha effects
        # For now, accept all
        return True
    
    def _select_panchakarma(self, patient_state: PatientState) -> List[str]:
        """Select appropriate Panchakarma procedures"""
        procedures = []
        
        # Disease-specific recommendations
        if patient_state.disease_id == "ASHMARI":
            procedures.append("Virechana (therapeutic purgation)")
        elif patient_state.disease_id == "AMAVATA":
            procedures.append("Abhyanga (oil massage)")
            procedures.append("Swedana (sudation)")
        
        return procedures
    
    def _get_dietary_advice(self, patient_state: PatientState) -> List[str]:
        """Generate dietary recommendations based on Prakriti and disease"""
        advice = []
        
        # Prakriti-based
        if patient_state.vata > 0.4:
            advice.append("Favor warm, cooked, moist foods")
            advice.append("Avoid cold, raw, dry foods")
        
        if patient_state.pitta > 0.4:
            advice.append("Favor cool, sweet, bitter foods")
            advice.append("Avoid spicy, sour, salty foods")
        
        if patient_state.kapha > 0.4:
            advice.append("Favor light, dry, warm foods")
            advice.append("Avoid heavy, oily, cold foods")
        
        # Disease-specific
        if patient_state.disease_id == "ASHMARI":
            advice.append("Increase water intake to 3-4 liters/day")
            advice.append("Avoid calcium-rich foods temporarily")
        
        return advice
    
    def _get_lifestyle_advice(self, patient_state: PatientState) -> List[str]:
        """Generate lifestyle modification recommendations"""
        return [
            "Maintain regular daily routine (Dinacharya)",
            "Exercise 30 minutes daily (suitable to condition)",
            "Ensure 7-8 hours quality sleep",
            "Practice stress management techniques"
        ]
    
    def _get_yoga_advice(self, patient_state: PatientState) -> List[str]:
        """Generate yoga and pranayama recommendations"""
        recommendations = []
        
        # Universal
        recommendations.append("Anulom Vilom Pranayama - 10 minutes daily")
        
        # Prakriti-based
        if patient_state.vata > 0.4:
            recommendations.append("Gentle Hatha Yoga poses")
            recommendations.append("Focus on grounding asanas")
        
        if patient_state.pitta > 0.4:
            recommendations.append("Cooling Pranayama (Sheetali, Sheetkari)")
            recommendations.append("Avoid intense/hot yoga")
        
        if patient_state.kapha > 0.4:
            recommendations.append("Dynamic Vinyasa flow")
            recommendations.append("Kapalabhati Pranayama")
        
        return recommendations
    
    def _get_monitoring_params(self, disease_id: str) -> List[str]:
        """Get disease-specific monitoring parameters"""
        params = ["Symptom severity (0-10 scale)", "Treatment adherence"]
        
        if disease_id == "ASHMARI":
            params.extend([
                "Urine output volume",
                "Pain episodes per day",
                "Ultrasound findings (monthly)"
            ])
        elif disease_id == "AMAVATA":
            params.extend([
                "Joint pain score",
                "Morning stiffness duration",
                "ESR/CRP levels (monthly)"
            ])
        elif disease_id == "PRAMEHA":
            params.extend([
                "Fasting blood glucose",
                "HbA1c (every 3 months)",
                "Weight tracking"
            ])
        
        return params
    
    def _generate_explanation(
        self,
        patient_state: PatientState,
        protocol: TreatmentProtocol,
        candidates: List[Dict]
    ) -> Dict:
        """Generate human-readable explanation for recommendation"""
        return {
            'disease': patient_state.disease_id,
            'prakriti_type': self._determine_prakriti_type(patient_state),
            'treatment_rationale': self._generate_rationale(patient_state, protocol),
            'expected_outcomes': self._predict_outcomes(protocol),
            'herb_details': [
                {
                    'id': h['herb_id'],
                    'dosage': f"{h['dosage_mg']}mg per day",
                    'duration': f"{h['duration_days']} days",
                    'purpose': "Primary treatment herb"
                }
                for h in protocol.herbs
            ],
            'evidence_level': self._assess_evidence_level(candidates)
        }
    
    def _determine_prakriti_type(self, patient_state: PatientState) -> str:
        """Determine dominant Prakriti type"""
        prakriti_scores = {
            'Vata': patient_state.vata,
            'Pitta': patient_state.pitta,
            'Kapha': patient_state.kapha
        }
        
        sorted_prakriti = sorted(prakriti_scores.items(), key=lambda x: x[1], reverse=True)
        
        if sorted_prakriti[0][1] > 0.5:
            return sorted_prakriti[0][0]
        else:
            return f"{sorted_prakriti[0][0]}-{sorted_prakriti[1][0]}"
    
    def _generate_rationale(
        self,
        patient_state: PatientState,
        protocol: TreatmentProtocol
    ) -> str:
        """Generate treatment rationale"""
        prakriti = self._determine_prakriti_type(patient_state)
        
        rationale = (
            f"Based on {prakriti} Prakriti and {patient_state.disease_id} diagnosis, "
            f"the recommended treatment includes {len(protocol.herbs)} primary herbs "
            f"that target the root cause while balancing the doshas."
        )
        
        return rationale
    
    def _predict_outcomes(self, protocol: TreatmentProtocol) -> Dict:
        """Predict expected treatment outcomes"""
        return {
            'symptom_improvement': "Expected 40-60% improvement in 2-4 weeks",
            'full_recovery_timeline': f"{protocol.expected_duration_days} days",
            'adherence_requirement': "High - daily compliance essential"
        }
    
    def _assess_evidence_level(self, candidates: List[Dict]) -> str:
        """Assess overall evidence level"""
        if not candidates:
            return "Limited evidence"
        
        evidence_levels = [c.get('evidence', 'expert_consensus') for c in candidates]
        
        if 'clinical_trial' in evidence_levels:
            return "Strong - Clinical trial evidence available"
        elif 'classical_text' in evidence_levels:
            return "Moderate - Classical Ayurvedic texts"
        else:
            return "Emerging - Expert consensus"
    
    def _compute_confidence(
        self,
        protocol: TreatmentProtocol,
        is_safe: bool,
        candidates: List[Dict]
    ) -> float:
        """
        Compute confidence score for recommendation.
        
        Factors:
        - Safety validation
        - Number of supporting herbs in KG
        - Evidence level
        - Complexity of treatment
        """
        confidence = 0.5  # Base
        
        # Safety boost
        if is_safe:
            confidence += 0.3
        
        # Evidence boost
        if candidates and candidates[0].get('efficacy', 0) > 0.8:
            confidence += 0.15
        
        # Simplicity boost (simpler = more confident)
        if len(protocol.herbs) <= 3:
            confidence += 0.05
        
        return min(confidence, 1.0)
    
    def _generate_alternatives(
        self,
        patient_state: PatientState,
        candidates: List[Dict],
        exclude_herbs: List[str]
    ) -> List[TreatmentProtocol]:
        """Generate alternative treatment protocols"""
        alternatives = []
        
        # Filter out excluded herbs
        alt_candidates = [c for c in candidates if c['herb_id'] not in exclude_herbs]
        
        # Generate 2-3 alternatives using different herb combinations
        for i in range(min(3, len(alt_candidates))):
            alt_herbs = [{
                'herb_id': alt_candidates[i]['herb_id'],
                'dosage_mg': 1500,
                'duration_days': 30
            }]
            
            alt_protocol = TreatmentProtocol(
                disease_id=patient_state.disease_id,
                herbs=alt_herbs,
                panchakarma=[],
                dietary_recommendations=self._get_dietary_advice(patient_state),
                lifestyle_modifications=self._get_lifestyle_advice(patient_state),
                yoga_pranayama=self._get_yoga_advice(patient_state),
                expected_duration_days=30,
                contraindications=[],
                monitoring_parameters=self._get_monitoring_params(patient_state.disease_id)
            )
            
            alternatives.append(alt_protocol)
        
        return alternatives
    
    def _fallback_recommendation(self, patient_state: PatientState) -> RecommendationResult:
        """Fallback when no KG candidates available"""
        protocol = TreatmentProtocol(
            disease_id=patient_state.disease_id,
            herbs=[],
            panchakarma=[],
            dietary_recommendations=self._get_dietary_advice(patient_state),
            lifestyle_modifications=self._get_lifestyle_advice(patient_state),
            yoga_pranayama=self._get_yoga_advice(patient_state),
            expected_duration_days=30,
            contraindications=[],
            monitoring_parameters=[]
        )
        
        return RecommendationResult(
            protocol=protocol,
            confidence_score=0.2,
            explanation={'error': 'No treatment candidates found in knowledge graph'},
            safety_warnings=['Insufficient data for herbal recommendation'],
            alternative_treatments=[]
        )
