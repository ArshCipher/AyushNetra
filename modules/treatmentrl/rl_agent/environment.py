"""
Treatment Environment for Reinforcement Learning

Models the AYUSH treatment process as a Markov Decision Process (MDP).
"""

import gym
from gym import spaces
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from ..knowledge_graph import AyushKnowledgeGraph, SafetyConstraints


@dataclass
class PatientState:
    """Complete patient state representation"""
    # Demographics
    age: float  # Normalized 0-1
    gender: int  # 0=male, 1=female, 2=other
    
    # Prakriti (body constitution)
    vata: float  # 0-1
    pitta: float  # 0-1
    kapha: float  # 0-1
    
    # Current disease
    disease_id: str
    disease_severity: float  # 0-1
    disease_duration_days: int
    
    # Symptoms (multi-hot encoding)
    symptoms: np.ndarray  # [num_symptoms] binary vector
    
    # Vital signs (normalized)
    bp_systolic: float
    bp_diastolic: float
    heart_rate: float
    temperature: float
    weight: float
    
    # Lab parameters (disease-specific, normalized)
    lab_values: np.ndarray  # [num_lab_params]
    
    # Current medications
    current_herbs: List[str]
    
    # Contraindications
    contraindications: List[str]
    
    def to_vector(self) -> np.ndarray:
        """Convert state to feature vector"""
        features = [
            self.age,
            self.gender / 2.0,  # Normalize
            self.vata,
            self.pitta,
            self.kapha,
            self.disease_severity,
            np.log10(self.disease_duration_days + 1) / 3.0,  # Log-normalize
            self.bp_systolic / 200.0,
            self.bp_diastolic / 120.0,
            self.heart_rate / 150.0,
            (self.temperature - 35.0) / 5.0,
            self.weight / 150.0
        ]
        
        features.extend(self.symptoms.tolist())
        features.extend(self.lab_values.tolist())
        
        return np.array(features, dtype=np.float32)


@dataclass
class TreatmentAction:
    """Treatment recommendation action"""
    herbs: List[Dict]  # [{'herb_id', 'dosage_mg', 'duration_days'}]
    panchakarma: List[str]  # Cleansing procedures
    dietary_advice: List[str]
    lifestyle_modifications: List[str]
    yoga_pranayama: List[str]


class TreatmentEnv(gym.Env):
    """
    OpenAI Gym environment for AYUSH treatment recommendation.
    
    State: Patient clinical data + disease info
    Action: Treatment recommendation (discrete herb selection + dosage)
    Reward: Multi-objective (symptom improvement + safety + adherence + principles + satisfaction)
    """
    
    def __init__(
        self,
        knowledge_graph: AyushKnowledgeGraph,
        num_symptoms: int = 50,
        num_lab_params: int = 10,
        max_herbs: int = 5,
        herb_vocabulary_size: int = 500
    ):
        """
        Args:
            knowledge_graph: AYUSH knowledge graph
            num_symptoms: Number of possible symptoms
            num_lab_params: Number of lab parameters
            max_herbs: Maximum herbs in a formulation
            herb_vocabulary_size: Total number of herbs in vocabulary
        """
        super().__init__()
        
        self.kg = knowledge_graph
        self.safety_constraints = SafetyConstraints()
        self.num_symptoms = num_symptoms
        self.num_lab_params = num_lab_params
        self.max_herbs = max_herbs
        self.herb_vocab_size = herb_vocabulary_size
        
        # State space: patient features + disease info
        state_dim = (
            12 +  # Demographics + vitals
            num_symptoms +
            num_lab_params
        )
        
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(state_dim,),
            dtype=np.float32
        )
        
        # Action space: Select herbs + dosages
        # Simplified: Multi-discrete action space
        # [herb1_id, herb1_dosage_level, herb2_id, herb2_dosage_level, ...]
        self.action_space = spaces.MultiDiscrete([
            herb_vocabulary_size,  # Herb 1 ID
            5,  # Dosage level (0=none, 1=low, 2=medium, 3=high, 4=very_high)
            herb_vocabulary_size,  # Herb 2 ID
            5,
            herb_vocabulary_size,  # Herb 3 ID
            5,
            herb_vocabulary_size,  # Herb 4 ID
            5,
            herb_vocabulary_size,  # Herb 5 ID
            5
        ])
        
        self.current_state = None
        self.episode_step = 0
        self.max_episode_steps = 1  # One-shot recommendation
        
    def reset(self, patient_state: Optional[PatientState] = None) -> np.ndarray:
        """
        Reset environment with new patient.
        
        Args:
            patient_state: Patient state (if None, generates random)
            
        Returns:
            observation: State vector
        """
        if patient_state is None:
            patient_state = self._generate_random_patient()
        
        self.current_state = patient_state
        self.episode_step = 0
        
        return patient_state.to_vector()
    
    def step(
        self,
        action: np.ndarray
    ) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute treatment recommendation.
        
        Args:
            action: Action vector from agent
            
        Returns:
            (next_state, reward, done, info)
        """
        # Decode action into treatment
        treatment = self._decode_action(action)
        
        # Validate safety
        is_safe, warnings = self.safety_constraints.validate_treatment_protocol(
            treatment.herbs,
            self.current_state.contraindications
        )
        
        # Compute reward
        reward, reward_components = self._compute_reward(treatment, is_safe)
        
        # Episode ends after one step (one-shot recommendation)
        done = True
        
        info = {
            'treatment': treatment,
            'is_safe': is_safe,
            'warnings': warnings,
            'reward_components': reward_components
        }
        
        self.episode_step += 1
        
        return self.current_state.to_vector(), reward, done, info
    
    def _decode_action(self, action: np.ndarray) -> TreatmentAction:
        """
        Convert action vector to treatment recommendation.
        
        Args:
            action: [herb1_id, dose1_level, herb2_id, dose2_level, ...]
            
        Returns:
            TreatmentAction
        """
        herbs = []
        
        # Dosage level mapping (mg/day)
        dosage_levels = {
            0: 0,     # None
            1: 500,   # Low
            2: 1500,  # Medium
            3: 3000,  # High
            4: 5000   # Very high
        }
        
        for i in range(0, len(action), 2):
            herb_id = int(action[i])
            dosage_level = int(action[i + 1])
            
            if dosage_level > 0:  # Skip if no herb selected
                herbs.append({
                    'herb_id': f"HERB_{herb_id}",
                    'dosage_mg': dosage_levels[dosage_level],
                    'duration_days': 30  # Default 30 days
                })
        
        # Simple heuristics for other components
        # (In practice, these would be learned or rule-based)
        treatment = TreatmentAction(
            herbs=herbs,
            panchakarma=[],  # Would be disease-specific
            dietary_advice=self._get_dietary_advice(),
            lifestyle_modifications=self._get_lifestyle_advice(),
            yoga_pranayama=self._get_yoga_advice()
        )
        
        return treatment
    
    def _compute_reward(
        self,
        treatment: TreatmentAction,
        is_safe: bool
    ) -> Tuple[float, Dict]:
        """
        Multi-objective reward function.
        
        Reward = 0.35*symptom_improvement + 0.20*adherence + 0.20*safety +
                 0.15*ayurvedic_principles + 0.10*patient_satisfaction
        
        Args:
            treatment: Recommended treatment
            is_safe: Safety validation result
            
        Returns:
            (total_reward, reward_components_dict)
        """
        components = {}
        
        # 1. Symptom improvement (estimated from KG efficacy)
        symptom_reward = self._estimate_efficacy(treatment)
        components['symptom_improvement'] = symptom_reward
        
        # 2. Treatment adherence (simpler = better adherence)
        adherence_reward = self._estimate_adherence(treatment)
        components['adherence'] = adherence_reward
        
        # 3. Safety (no contraindications, appropriate dosages)
        safety_reward = 1.0 if is_safe else 0.0
        components['safety'] = safety_reward
        
        # 4. Adherence to Ayurvedic principles
        principles_reward = self._check_ayurvedic_principles(treatment)
        components['ayurvedic_principles'] = principles_reward
        
        # 5. Patient satisfaction (estimated)
        satisfaction_reward = 0.7  # Placeholder - would come from real feedback
        components['satisfaction'] = satisfaction_reward
        
        # Weighted sum
        total_reward = (
            0.35 * symptom_reward +
            0.20 * adherence_reward +
            0.20 * safety_reward +
            0.15 * principles_reward +
            0.10 * satisfaction_reward
        )
        
        return total_reward, components
    
    def _estimate_efficacy(self, treatment: TreatmentAction) -> float:
        """
        Estimate symptom improvement from treatment.
        Uses KG efficacy scores.
        """
        if not treatment.herbs:
            return 0.0
        
        # Get efficacy scores from knowledge graph
        efficacy_scores = []
        
        for herb_data in treatment.herbs:
            # Query KG for efficacy (simplified)
            # In practice, query kg.get_treatment_candidates()
            efficacy_scores.append(0.7)  # Placeholder
        
        # Average efficacy
        return np.mean(efficacy_scores) if efficacy_scores else 0.0
    
    def _estimate_adherence(self, treatment: TreatmentAction) -> float:
        """
        Estimate patient adherence based on complexity.
        Simpler treatments = better adherence.
        """
        num_herbs = len(treatment.herbs)
        
        if num_herbs == 0:
            return 0.0
        elif num_herbs <= 2:
            return 1.0
        elif num_herbs <= 5:
            return 0.8
        else:
            return 0.5
    
    def _check_ayurvedic_principles(self, treatment: TreatmentAction) -> float:
        """
        Check adherence to classical Ayurvedic principles.
        
        - Prakriti-based herb selection
        - Dosha balancing
        - Rasa (taste) balance
        """
        # Placeholder - would check against Prakriti
        # e.g., Vata patients should get warming, oily herbs
        
        prakriti_match_score = 0.8  # Placeholder
        dosha_balance_score = 0.7   # Placeholder
        
        return (prakriti_match_score + dosha_balance_score) / 2.0
    
    def _get_dietary_advice(self) -> List[str]:
        """Get disease-specific dietary recommendations"""
        return [
            "Avoid spicy foods",
            "Increase water intake",
            "Eat warm, cooked meals"
        ]
    
    def _get_lifestyle_advice(self) -> List[str]:
        """Get lifestyle modification recommendations"""
        return [
            "Regular sleep schedule",
            "Daily exercise 30 minutes",
            "Stress management techniques"
        ]
    
    def _get_yoga_advice(self) -> List[str]:
        """Get yoga/pranayama recommendations"""
        return [
            "Anulom Vilom pranayama 10 minutes daily",
            "Surya Namaskar 5 rounds",
            "Shavasana for relaxation"
        ]
    
    def _generate_random_patient(self) -> PatientState:
        """Generate random patient for testing"""
        return PatientState(
            age=np.random.uniform(0.2, 0.9),
            gender=np.random.randint(0, 3),
            vata=np.random.uniform(0.2, 0.5),
            pitta=np.random.uniform(0.2, 0.5),
            kapha=np.random.uniform(0.2, 0.5),
            disease_id="TEST_DISEASE",
            disease_severity=np.random.uniform(0.3, 0.8),
            disease_duration_days=np.random.randint(7, 365),
            symptoms=np.random.binomial(1, 0.3, self.num_symptoms),
            bp_systolic=120.0,
            bp_diastolic=80.0,
            heart_rate=75.0,
            temperature=37.0,
            weight=70.0,
            lab_values=np.random.uniform(0.3, 0.7, self.num_lab_params),
            current_herbs=[],
            contraindications=[]
        )
