"""
Train PPO Agent (Simplified)

Trains PPO agent using Stable-Baselines3.
"""

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv
from pathlib import Path
import argparse


class SimpleTreatmentEnv(gym.Env):
    """Simplified treatment environment"""
    
    def __init__(self):
        super().__init__()
        
        self.observation_space = gym.spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(156,),
            dtype=np.float32
        )
        
        self.action_space = gym.spaces.Box(
            low=0.0,
            high=1.0,
            shape=(50,),
            dtype=np.float32
        )
        
        self.state = None
    
    def reset(self):
        """Reset environment"""
        # Generate random patient state
        age = np.random.randint(20, 70) / 100
        gender = np.random.choice([0, 1])
        prakriti = np.random.dirichlet([1, 1, 1])
        vitals = np.random.randn(10) * 0.1
        symptoms = np.zeros(50)
        symptoms[np.random.choice(50, np.random.randint(3, 8), replace=False)] = 1
        labs = np.random.randn(30) * 0.2
        severity = np.random.uniform(0, 1)
        dosha = np.random.rand(3) - 0.5
        
        self.state = np.concatenate([
            [age, gender],
            prakriti,
            vitals,
            symptoms,
            labs,
            [severity],
            dosha,
            np.zeros(57)
        ]).astype(np.float32)
        
        return self.state
    
    def step(self, action):
        """Execute treatment action"""
        # Compute reward
        severity = self.state[103]
        n_herbs = np.sum(action > 0.1)
        
        symptom_improvement = np.random.uniform(0.3, 0.5)
        adherence = max(0.5, 1.0 - (n_herbs - 2) * 0.1) * 0.2
        safety = np.random.uniform(0.9, 1.0) * 0.2
        
        reward = symptom_improvement * 0.35 + adherence + safety + 0.25
        
        # Done
        done = True
        
        # Next state (not used for single-step)
        next_state = self.state.copy()
        
        return next_state, reward, done, {}


def train_ppo(n_episodes=1000):
    """Train PPO agent"""
    
    print(f"Training PPO agent for {n_episodes} episodes...")
    
    # Create environment
    env = DummyVecEnv([lambda: SimpleTreatmentEnv()])
    
    # Create PPO model
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=2048,
        batch_size=64,
        n_epochs=10,
        verbose=1
    )
    
    # Train
    total_timesteps = n_episodes * 1  # 1 step per episode
    model.learn(total_timesteps=total_timesteps)
    
    print(f"\n✅ PPO training complete!")
    
    return model


def main():
    parser = argparse.ArgumentParser(description="Train PPO agent")
    parser.add_argument('--episodes', type=int, default=1000, help='Training episodes')
    parser.add_argument('--output', type=str, required=True, help='Output model path')
    
    args = parser.parse_args()
    
    # Train
    model = train_ppo(n_episodes=args.episodes)
    
    # Save
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    model.save(output_path.with_suffix(''))  # SB3 adds .zip
    
    print(f"\n💾 Model saved to: {output_path}")


if __name__ == "__main__":
    main()
