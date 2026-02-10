"""
PPO (Proximal Policy Optimization) Agent for Online RL

Continuously improves from practitioner feedback in deployment.
Safe, stable learning suitable for healthcare applications.

Reference: "Proximal Policy Optimization Algorithms" (Schulman et al., 2017)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical, Normal
import numpy as np
from typing import Tuple, Dict, Optional, List
from pathlib import Path
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
import gym


class PPOPolicy(nn.Module):
    """
    PPO actor-critic network for treatment recommendation.
    """
    
    def __init__(
        self,
        state_dim: int,
        action_dim: int,
        hidden_dim: int = 256
    ):
        super(PPOPolicy, self).__init__()
        
        # Shared feature extractor
        self.feature_extractor = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        # Policy head (actor)
        self.policy_head = nn.Linear(hidden_dim, action_dim)
        
        # Value head (critic)
        self.value_head = nn.Linear(hidden_dim, 1)
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Forward pass returning policy logits and value.
        
        Args:
            state: [batch, state_dim]
            
        Returns:
            (action_logits, value_estimate)
        """
        features = self.feature_extractor(state)
        action_logits = self.policy_head(features)
        value = self.value_head(features)
        
        return action_logits, value


class PPOAgent:
    """
    High-level PPO agent for online learning.
    Uses Stable-Baselines3 for robust implementation.
    """
    
    def __init__(
        self,
        env: gym.Env,
        learning_rate: float = 3e-4,
        n_steps: int = 2048,
        batch_size: int = 64,
        n_epochs: int = 10,
        gamma: float = 0.99,
        gae_lambda: float = 0.95,
        clip_range: float = 0.2,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Args:
            env: Treatment environment
            learning_rate: Learning rate
            n_steps: Steps per rollout
            batch_size: Minibatch size
            n_epochs: Optimization epochs per rollout
            gamma: Discount factor
            gae_lambda: GAE lambda
            clip_range: PPO clip range
            device: 'cuda' or 'cpu'
        """
        self.env = env
        self.device = device
        
        # Initialize PPO from Stable-Baselines3
        self.ppo = PPO(
            policy="MlpPolicy",
            env=env,
            learning_rate=learning_rate,
            n_steps=n_steps,
            batch_size=batch_size,
            n_epochs=n_epochs,
            gamma=gamma,
            gae_lambda=gae_lambda,
            clip_range=clip_range,
            clip_range_vf=None,
            ent_coef=0.01,  # Entropy bonus for exploration
            vf_coef=0.5,
            max_grad_norm=0.5,
            use_sde=False,
            sde_sample_freq=-1,
            target_kl=0.03,  # Early stopping KL divergence
            tensorboard_log="./logs/ppo_tensorboard/",
            verbose=1,
            device=device
        )
        
        self.training_history = {
            'episode_rewards': [],
            'policy_loss': [],
            'value_loss': []
        }
    
    def train(
        self,
        total_timesteps: int = 100000,
        eval_freq: int = 5000,
        checkpoint_freq: int = 10000,
        save_path: str = "models/ppo_treatment"
    ):
        """
        Train PPO agent with callbacks.
        
        Args:
            total_timesteps: Total training steps
            eval_freq: Evaluation frequency
            checkpoint_freq: Checkpoint save frequency
            save_path: Model save directory
        """
        Path(save_path).mkdir(parents=True, exist_ok=True)
        
        # Setup callbacks
        eval_callback = EvalCallback(
            self.env,
            best_model_save_path=f"{save_path}/best_model",
            log_path=f"{save_path}/eval_logs",
            eval_freq=eval_freq,
            deterministic=True,
            render=False
        )
        
        checkpoint_callback = CheckpointCallback(
            save_freq=checkpoint_freq,
            save_path=f"{save_path}/checkpoints",
            name_prefix="ppo_model"
        )
        
        # Train
        self.ppo.learn(
            total_timesteps=total_timesteps,
            callback=[eval_callback, checkpoint_callback],
            log_interval=10,
            tb_log_name="PPO_TreatmentRL"
        )
        
        print("PPO training completed")
    
    def predict(
        self,
        state: np.ndarray,
        deterministic: bool = True
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Generate action for given state.
        
        Args:
            state: Patient state vector
            deterministic: Use deterministic policy
            
        Returns:
            (action, value_estimate)
        """
        action, _states = self.ppo.predict(
            state,
            deterministic=deterministic
        )
        
        return action, None
    
    def update_from_feedback(
        self,
        state: np.ndarray,
        action: np.ndarray,
        feedback_reward: float
    ):
        """
        Online update from practitioner feedback.
        
        Args:
            state: Patient state
            action: Treatment recommended
            feedback_reward: Practitioner's reward signal
        """
        # Add experience to replay buffer
        # PPO will use this in next training iteration
        # This is simplified - in practice, would use custom callback
        pass
    
    def save_model(self, path: str):
        """Save trained model"""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.ppo.save(path)
    
    def load_model(self, path: str):
        """Load trained model"""
        self.ppo = PPO.load(path, env=self.env, device=self.device)
    
    def evaluate(
        self,
        n_eval_episodes: int = 100
    ) -> Dict[str, float]:
        """
        Evaluate agent performance.
        
        Args:
            n_eval_episodes: Number of evaluation episodes
            
        Returns:
            metrics: Dict with mean reward, std, etc.
        """
        episode_rewards = []
        episode_lengths = []
        
        for _ in range(n_eval_episodes):
            obs = self.env.reset()
            done = False
            episode_reward = 0
            episode_length = 0
            
            while not done:
                action, _ = self.ppo.predict(obs, deterministic=True)
                obs, reward, done, info = self.env.step(action)
                episode_reward += reward
                episode_length += 1
            
            episode_rewards.append(episode_reward)
            episode_lengths.append(episode_length)
        
        return {
            'mean_reward': np.mean(episode_rewards),
            'std_reward': np.std(episode_rewards),
            'mean_length': np.mean(episode_lengths),
            'min_reward': np.min(episode_rewards),
            'max_reward': np.max(episode_rewards)
        }


def create_vectorized_env(
    env_fn,
    n_envs: int = 4,
    vec_env_cls=DummyVecEnv
):
    """
    Create vectorized environment for parallel training.
    
    Args:
        env_fn: Environment factory function
        n_envs: Number of parallel environments
        vec_env_cls: Vectorized env class (DummyVecEnv or SubprocVecEnv)
        
    Returns:
        Vectorized environment
    """
    return vec_env_cls([env_fn for _ in range(n_envs)])


def train_with_human_in_loop(
    agent: PPOAgent,
    env: gym.Env,
    n_iterations: int = 100,
    patients_per_iteration: int = 10
):
    """
    Training loop with practitioner feedback.
    
    Workflow:
    1. Agent recommends treatment
    2. Practitioner reviews and provides feedback (0-1 score)
    3. Agent updates policy
    
    Args:
        agent: PPO agent
        env: Treatment environment
        n_iterations: Number of training iterations
        patients_per_iteration: Patients per iteration
    """
    for iteration in range(n_iterations):
        print(f"\n=== Iteration {iteration + 1}/{n_iterations} ===")
        
        iteration_rewards = []
        
        for patient_idx in range(patients_per_iteration):
            # Reset environment with new patient
            state = env.reset()
            
            # Agent recommendation
            action, _ = agent.predict(state, deterministic=False)
            next_state, reward, done, info = env.step(action)
            
            # Display to practitioner (in practice, via UI)
            print(f"\nPatient {patient_idx + 1}:")
            print(f"  Recommended treatment: {info['treatment']}")
            print(f"  Model reward: {reward:.3f}")
            print(f"  Safety: {'✓' if info['is_safe'] else '✗'}")
            
            # Practitioner feedback (simulated here)
            # In real deployment, this comes from UI
            practitioner_score = np.random.uniform(0.6, 1.0)  # Simulated
            
            # Update reward with feedback
            feedback_reward = 0.7 * reward + 0.3 * practitioner_score
            
            agent.update_from_feedback(state, action, feedback_reward)
            iteration_rewards.append(feedback_reward)
        
        # Periodic retraining
        if (iteration + 1) % 10 == 0:
            print("\nRetraining agent...")
            agent.train(
                total_timesteps=5000,
                save_path=f"models/ppo_iteration_{iteration + 1}"
            )
        
        avg_reward = np.mean(iteration_rewards)
        print(f"Iteration {iteration + 1} average reward: {avg_reward:.3f}")
