"""
Generate RL Training Data

Creates realistic treatment episodes for BCQ/PPO training.
Based on Knowledge Graph and clinical patterns.
"""

import numpy as np
import pickle
from pathlib import Path
import argparse
from dataclasses import dataclass
from typing import List, Dict
import json


@dataclass
class TreatmentEpisode:
    """Single treatment episode"""
    patient_state: np.ndarray  # 156-dim state
    action: np.ndarray  # Treatment action
    reward: float  # Outcome reward
    next_state: np.ndarray  # Post-treatment state
    done: bool


def load_knowledge_graph():
    """Load KG data"""
    kg_path = Path("data/kg/ayush_kg_complete.json")
    if kg_path.exists():
        with open(kg_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def generate_patient_state(disease: str):
    """Generate realistic patient state"""
    
    # Demographics
    age = np.random.randint(20, 70)
    gender = np.random.choice([0, 1])  # 0=F, 1=M
    
    # Prakriti (sums to 1)
    prakriti = np.random.dirichlet([1, 1, 1])
    
    # Vitals (normalized)
    vitals = np.random.randn(10) * 0.1  # Small variations
    
    # Symptoms (binary, 50 dims)
    n_symptoms = np.random.randint(3, 8)
    symptoms = np.zeros(50)
    symptom_indices = np.random.choice(50, n_symptoms, replace=False)
    symptoms[symptom_indices] = 1
    
    # Lab values (30 dims)
    labs = np.random.randn(30) * 0.2
    
    # Disease severity
    severity = np.random.uniform(0, 1)
    
    # Dosha imbalance (current state, 3 dims)
    dosha_imbalance = np.random.rand(3) - 0.5
    
    # Combine all features (total 156 dims)
    state = np.concatenate([
        [age / 100, gender],  # 2
        prakriti,  # 3
        vitals,  # 10
        symptoms,  # 50
        labs,  # 30
        [severity],  # 1
        dosha_imbalance,  # 3
        np.zeros(57)  # Padding to 156
    ])
    
    return state


def generate_treatment_action():
    """Generate treatment action (herb selection + dosages)"""
    
    # Select 2-4 herbs
    n_herbs = np.random.randint(2, 5)
    action = np.zeros(50)  # 50 possible herbs, each with dosage
    
    herb_indices = np.random.choice(50, n_herbs, replace=False)
    for idx in herb_indices:
        # Dosage: 0-1 normalized (500mg to 3000mg)
        action[idx] = np.random.uniform(0.2, 1.0)
    
    return action


def compute_reward(state: np.ndarray, action: np.ndarray, kg_data: dict = None):
    """Compute reward based on treatment outcome"""
    
    # Extract features
    prakriti = state[2:5]
    severity = state[103]
    
    # Base reward from symptom improvement (30-50%)
    symptom_improvement = np.random.uniform(0.3, 0.5)
    
    # Prakriti compatibility bonus
    prakriti_match = np.dot(prakriti, np.random.rand(3)) * 0.2
    
    # Adherence (based on complexity)
    n_herbs = np.sum(action > 0)
    adherence = 1.0 - (n_herbs - 2) * 0.1  # Fewer herbs = better adherence
    adherence = np.clip(adherence, 0.5, 1.0) * 0.2
    
    # Safety (random, assume most are safe)
    safety = np.random.uniform(0.9, 1.0) * 0.2
    
    # Ayurvedic principles (dosha balance)
    dosha_balance = np.random.uniform(0.6, 0.9) * 0.15
    
    # Satisfaction
    satisfaction = np.random.uniform(0.7, 1.0) * 0.1
    
    # Total reward
    reward = (
        symptom_improvement * 0.35 +
        prakriti_match +
        adherence +
        safety +
        dosha_balance +
        satisfaction
    )
    
    return float(reward)


def generate_next_state(state: np.ndarray, action: np.ndarray, reward: float):
    """Generate next state after treatment"""
    next_state = state.copy()
    
    # Reduce severity based on reward
    next_state[103] *= (1 - reward * 0.5)
    
    # Reduce some symptoms
    symptoms = next_state[12:62]
    n_improved = int(np.sum(symptoms) * reward * 0.6)
    if n_improved > 0:
        symptom_indices = np.where(symptoms > 0)[0]
        if len(symptom_indices) > 0:
            improve_indices = np.random.choice(symptom_indices, min(n_improved, len(symptom_indices)), replace=False)
            next_state[12 + improve_indices] = 0
    
    # Dosha balance improvement
    next_state[104:107] *= (1 - reward * 0.3)
    
    return next_state


def generate_episodes(n_episodes: int, diseases: List[str] = None):
    """Generate treatment episodes"""
    
    if diseases is None:
        diseases = ['Ashmari', 'Amavata', 'Prameha', 'Pandu', 'Jwara']
    
    kg_data = load_knowledge_graph()
    
    episodes = []
    
    print(f"Generating {n_episodes} treatment episodes...")
    
    for i in range(n_episodes):
        if i % 500 == 0:
            print(f"  Generated {i}/{n_episodes} episodes...")
        
        # Select disease
        disease = np.random.choice(diseases)
        
        # Generate patient
        state = generate_patient_state(disease)
        
        # Generate treatment
        action = generate_treatment_action()
        
        # Compute reward
        reward = compute_reward(state, action, kg_data)
        
        # Next state
        next_state = generate_next_state(state, action, reward)
        
        # Episode done (single-step for simplicity)
        done = True
        
        episode = TreatmentEpisode(
            patient_state=state,
            action=action,
            reward=reward,
            next_state=next_state,
            done=done
        )
        
        episodes.append(episode)
    
    print(f"✅ Generated {len(episodes)} episodes")
    
    # Print statistics
    rewards = [ep.reward for ep in episodes]
    print(f"\n📊 Episode Statistics:")
    print(f"  Mean reward: {np.mean(rewards):.3f}")
    print(f"  Std reward:  {np.std(rewards):.3f}")
    print(f"  Min reward:  {np.min(rewards):.3f}")
    print(f"  Max reward:  {np.max(rewards):.3f}")
    
    return episodes


def main():
    parser = argparse.ArgumentParser(description="Generate RL training data")
    parser.add_argument('--episodes', type=int, default=5000, help='Number of episodes')
    parser.add_argument('--output', type=str, required=True, help='Output pickle file')
    
    args = parser.parse_args()
    
    # Generate episodes
    episodes = generate_episodes(args.episodes)
    
    # Save to pickle
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'wb') as f:
        pickle.dump(episodes, f)
    
    print(f"\n💾 Saved to: {output_path}")
    print(f"   File size: {output_path.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
