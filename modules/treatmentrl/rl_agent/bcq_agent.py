"""
BCQ (Batch-Constrained Q-Learning) Agent for Offline RL

Learns from historical AHMIS treatment data without online exploration.
Prevents extrapolation errors by constraining actions to behavior policy support.

Reference: "Off-Policy Deep Reinforcement Learning without Exploration" (Fujimoto et al., 2019)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import numpy as np
from typing import Tuple, Dict, Optional
from pathlib import Path
import d3rlpy
from d3rlpy.algos import BCQ as D3RLPY_BCQ
from d3rlpy.dataset import MDPDataset
from d3rlpy.metrics.scorer import evaluate_on_environment, td_error_scorer
from d3rlpy.metrics.scorer import average_value_estimation_scorer


class BCQPolicy(nn.Module):
    """
    BCQ policy network with perturbation model.
    """
    
    def __init__(
        self,
        state_dim: int,
        action_dim: int,
        hidden_dim: int = 256,
        max_action: float = 1.0
    ):
        super(BCQPolicy, self).__init__()
        
        self.max_action = max_action
        
        # Q-networks (twin)
        self.q1 = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
        
        self.q2 = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
        
        # Generative model (VAE) for behavior cloning
        self.encoder = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        self.mu = nn.Linear(hidden_dim, action_dim)
        self.logvar = nn.Linear(hidden_dim, action_dim)
        
        self.decoder = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
            nn.Tanh()
        )
        
        # Perturbation model
        self.perturbation = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
            nn.Tanh()
        )
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """Generate action from state"""
        # Sample from VAE decoder
        z = torch.randn((state.shape[0], state.shape[1])).to(state.device)
        action = self.decoder(torch.cat([state, z], dim=1))
        
        # Apply perturbation
        perturbed_action = action + 0.05 * self.perturbation(
            torch.cat([state, action], dim=1)
        )
        
        return self.max_action * perturbed_action


class BCQAgent:
    """
    High-level BCQ agent for offline RL training.
    Uses d3rlpy library for robust implementation.
    """
    
    def __init__(
        self,
        state_dim: int,
        action_dim: int,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Args:
            state_dim: State feature dimension
            action_dim: Action dimension
            device: 'cuda' or 'cpu'
        """
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.device = device
        
        # Initialize d3rlpy BCQ algorithm
        self.bcq = D3RLPY_BCQ(
            actor_learning_rate=1e-4,
            critic_learning_rate=1e-3,
            imitator_learning_rate=1e-3,
            batch_size=256,
            n_action_samples=10,
            action_flexibility=0.05,
            lam=0.75,
            use_gpu=(device == 'cuda')
        )
        
        self.training_history = {
            'td_error': [],
            'value_estimate': []
        }
    
    def train(
        self,
        dataset: MDPDataset,
        n_epochs: int = 100,
        eval_episodes: int = 10
    ):
        """
        Train BCQ agent on offline dataset.
        
        Args:
            dataset: MDP dataset from historical data
            n_epochs: Training epochs
            eval_episodes: Episodes for evaluation
        """
        # Train with d3rlpy
        self.bcq.fit(
            dataset,
            n_epochs=n_epochs,
            scorers={
                'td_error': td_error_scorer,
                'value_estimate': average_value_estimation_scorer
            },
            show_progress=True
        )
        
        print("BCQ training completed")
    
    def predict(
        self,
        state: np.ndarray,
        deterministic: bool = True
    ) -> np.ndarray:
        """
        Generate action for given state.
        
        Args:
            state: Patient state vector
            deterministic: Use deterministic policy
            
        Returns:
            action: Treatment action
        """
        return self.bcq.predict(state)
    
    def save_model(self, path: str):
        """Save trained model"""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.bcq.save_model(path)
    
    def load_model(self, path: str):
        """Load trained model"""
        self.bcq = D3RLPY_BCQ.from_json(path)


def create_dataset_from_ahmis_data(
    observations: np.ndarray,
    actions: np.ndarray,
    rewards: np.ndarray,
    terminals: np.ndarray
) -> MDPDataset:
    """
    Create d3rlpy dataset from AHMIS historical data.
    
    Args:
        observations: [N, state_dim] patient states
        actions: [N, action_dim] treatments given
        rewards: [N] treatment outcomes
        terminals: [N] episode termination flags
        
    Returns:
        MDPDataset for BCQ training
    """
    dataset = MDPDataset(
        observations=observations,
        actions=actions,
        rewards=rewards,
        terminals=terminals,
        discrete_action=False
    )
    
    return dataset


def extract_ahmis_dataset(
    data_path: str,
    state_features: list,
    action_features: list,
    outcome_metric: str = 'symptom_improvement'
) -> MDPDataset:
    """
    Extract and preprocess AHMIS data for offline RL.
    
    Args:
        data_path: Path to AHMIS CSV/JSON data
        state_features: List of column names for state
        action_features: List of column names for actions
        outcome_metric: Outcome metric for reward
        
    Returns:
        MDPDataset
    """
    import pandas as pd
    
    # Load data
    df = pd.read_csv(data_path)
    
    # Extract states
    observations = df[state_features].values.astype(np.float32)
    
    # Extract actions
    actions = df[action_features].values.astype(np.float32)
    
    # Compute rewards
    # Reward function matches environment definition
    symptom_improvement = df[outcome_metric].values
    adherence = df.get('adherence_rate', 0.8)
    safety = df.get('safety_score', 1.0)
    
    rewards = (
        0.35 * symptom_improvement +
        0.20 * adherence +
        0.20 * safety +
        0.15 * 0.7 +  # Ayurvedic principles (estimated)
        0.10 * 0.7    # Satisfaction (estimated)
    ).astype(np.float32)
    
    # All episodes are single-step (one-shot recommendation)
    terminals = np.ones(len(df), dtype=np.float32)
    
    return create_dataset_from_ahmis_data(
        observations, actions, rewards, terminals
    )
