"""
Train BCQ Agent (Simplified for 5-day competition)

Trains a lightweight BCQ agent on treatment data.
"""

import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import pickle
from pathlib import Path
import argparse
from tqdm import tqdm


class SimpleBCQNetwork(nn.Module):
    """Simplified BCQ Q-network"""
    
    def __init__(self, state_dim=156, action_dim=50):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(state_dim + action_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1)
        )
    
    def forward(self, state, action):
        """Predict Q-value"""
        x = torch.cat([state, action], dim=1)
        return self.network(x)


def train_bcq(episodes, n_epochs=500, batch_size=64, lr=1e-3):
    """Train BCQ agent"""
    
    print(f"Training BCQ agent...")
    print(f"  Episodes: {len(episodes)}")
    print(f"  Epochs: {n_epochs}")
    print(f"  Batch size: {batch_size}")
    
    # Create Q-network
    q_network = SimpleBCQNetwork()
    optimizer = optim.Adam(q_network.parameters(), lr=lr)
    criterion = nn.MSELoss()
    
    # Prepare data
    states = torch.FloatTensor([ep.patient_state for ep in episodes])
    actions = torch.FloatTensor([ep.action for ep in episodes])
    rewards = torch.FloatTensor([ep.reward for ep in episodes])
    next_states = torch.FloatTensor([ep.next_state for ep in episodes])
    
    print(f"\nData shapes:")
    print(f"  States: {states.shape}")
    print(f"  Actions: {actions.shape}")
    print(f"  Rewards: {rewards.shape}")
    
    # Training loop
    best_loss = float('inf')
    
    for epoch in range(n_epochs):
        epoch_losses = []
        
        # Shuffle data
        indices = torch.randperm(len(episodes))
        
        for i in range(0, len(indices), batch_size):
            batch_idx = indices[i:i+batch_size]
            
            batch_states = states[batch_idx]
            batch_actions = actions[batch_idx]
            batch_rewards = rewards[batch_idx]
            batch_next_states = next_states[batch_idx]
            
            # Predict Q-values
            q_values = q_network(batch_states, batch_actions).squeeze()
            
            # Target Q-values (simplified: just rewards for terminal states)
            target_q = batch_rewards
            
            # Compute loss
            loss = criterion(q_values, target_q)
            
            # Optimize
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            
            epoch_losses.append(loss.item())
        
        avg_loss = np.mean(epoch_losses)
        
        if epoch % 50 == 0:
            print(f"Epoch {epoch:3d}/{n_epochs} | Loss: {avg_loss:.4f}")
        
        if avg_loss < best_loss:
            best_loss = avg_loss
    
    print(f"\n✅ Training complete! Best loss: {best_loss:.4f}")
    
    return q_network


def main():
    parser = argparse.ArgumentParser(description="Train BCQ agent")
    parser.add_argument('--data', type=str, required=True, help='Training data pickle')
    parser.add_argument('--epochs', type=int, default=500, help='Training epochs')
    parser.add_argument('--output', type=str, required=True, help='Output model path')
    
    args = parser.parse_args()
    
    # Load data
    print(f"Loading training data from: {args.data}")
    with open(args.data, 'rb') as f:
        episodes = pickle.load(f)
    
    print(f"Loaded {len(episodes)} episodes")
    
    # Train
    model = train_bcq(episodes, n_epochs=args.epochs)
    
    # Save model
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    torch.save(model.state_dict(), output_path)
    
    print(f"\n💾 Model saved to: {output_path}")
    print(f"   Size: {output_path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
