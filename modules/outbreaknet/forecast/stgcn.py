"""
Spatiotemporal Graph Convolutional Network (STGCN) for Disease Outbreak Forecasting

Implementation based on:
"Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for 
Traffic Forecasting" (Yu et al., 2018)

Novel contribution: Prakriti-weighted graph edges for AYUSH disease modeling.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import ChebConv
from typing import Optional, Tuple, List
import numpy as np
from pathlib import Path
import json


class TemporalConvBlock(nn.Module):
    """
    Temporal Convolutional Block with gated activation.
    
    Uses 1D convolutions to capture temporal dependencies.
    """
    
    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        kernel_size: int = 3
    ):
        super(TemporalConvBlock, self).__init__()
        
        self.conv1 = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size=(1, kernel_size),
            padding=(0, kernel_size // 2)
        )
        self.conv2 = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size=(1, kernel_size),
            padding=(0, kernel_size // 2)
        )
        self.batch_norm = nn.BatchNorm2d(out_channels)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [batch, features, nodes, time]
            
        Returns:
            [batch, features, nodes, time]
        """
        # Gated Linear Unit (GLU)
        p = self.conv1(x)
        q = torch.sigmoid(self.conv2(x))
        
        # Element-wise product
        out = p * q
        
        # Residual connection
        if x.shape[1] == out.shape[1]:
            out = out + x
        
        return self.batch_norm(out)


class SpatialConvBlock(nn.Module):
    """
    Spatial Graph Convolutional Block using Chebyshev polynomials.
    
    Captures spatial dependencies through graph structure.
    """
    
    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        K: int = 3
    ):
        """
        Args:
            in_channels: Input feature dimension
            out_channels: Output feature dimension
            K: Order of Chebyshev polynomials
        """
        super(SpatialConvBlock, self).__init__()
        
        self.cheb_conv = ChebConv(in_channels, out_channels, K=K)
        self.batch_norm = nn.BatchNorm1d(out_channels)
    
    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_weight: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Args:
            x: [num_nodes, in_channels]
            edge_index: [2, num_edges]
            edge_weight: [num_edges]
            
        Returns:
            [num_nodes, out_channels]
        """
        out = self.cheb_conv(x, edge_index, edge_weight)
        out = self.batch_norm(out)
        out = F.relu(out)
        
        return out


class STConvBlock(nn.Module):
    """
    Spatiotemporal Convolutional Block.
    
    Combines temporal and spatial convolutions with attention mechanism.
    """
    
    def __init__(
        self,
        in_channels: int,
        spatial_channels: int,
        out_channels: int,
        num_nodes: int,
        K: int = 3
    ):
        super(STConvBlock, self).__init__()
        
        self.temporal1 = TemporalConvBlock(in_channels, spatial_channels)
        self.spatial = SpatialConvBlock(spatial_channels, spatial_channels, K)
        self.temporal2 = TemporalConvBlock(spatial_channels, out_channels)
        
        # Multi-head attention for seasonality
        self.attention = nn.MultiheadAttention(
            embed_dim=out_channels,
            num_heads=4,
            batch_first=True
        )
        
        self.num_nodes = num_nodes
        self.batch_norm = nn.BatchNorm2d(out_channels)
    
    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_weight: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Args:
            x: [batch, features, nodes, time]
            edge_index: [2, num_edges]
            edge_weight: [num_edges]
            
        Returns:
            [batch, features, nodes, time]
        """
        batch_size, _, num_nodes, time_steps = x.shape
        
        # Temporal convolution
        x = self.temporal1(x)  # [batch, spatial_channels, nodes, time]
        
        # Spatial convolution (process each time step)
        spatial_features = []
        for t in range(time_steps):
            # Extract features for time t
            x_t = x[:, :, :, t]  # [batch, channels, nodes]
            x_t = x_t.permute(0, 2, 1).contiguous()  # [batch, nodes, channels]
            x_t = x_t.view(-1, x_t.shape[-1])  # [batch*nodes, channels]
            
            # Apply graph convolution
            out_t = self.spatial(x_t, edge_index, edge_weight)
            
            # Reshape back
            out_t = out_t.view(batch_size, num_nodes, -1)  # [batch, nodes, channels]
            spatial_features.append(out_t)
        
        # Stack temporal dimension
        x = torch.stack(spatial_features, dim=-1)  # [batch, nodes, channels, time]
        x = x.permute(0, 2, 1, 3)  # [batch, channels, nodes, time]
        
        # Temporal convolution
        x = self.temporal2(x)  # [batch, out_channels, nodes, time]
        
        # Multi-head attention for seasonality
        x_att = x.permute(0, 2, 3, 1)  # [batch, nodes, time, channels]
        x_att = x_att.reshape(batch_size * num_nodes, time_steps, -1)
        
        att_out, _ = self.attention(x_att, x_att, x_att)
        att_out = att_out.reshape(batch_size, num_nodes, time_steps, -1)
        att_out = att_out.permute(0, 3, 1, 2)  # [batch, channels, nodes, time]
        
        # Residual connection
        x = x + att_out
        
        return self.batch_norm(x)


class STGCNModel(nn.Module):
    """
    Full STGCN model for disease outbreak forecasting.
    
    Architecture:
    - Input: Historical disease counts + features
    - 2 ST-Conv blocks
    - Fully connected output layer
    - Output: Future disease counts
    """
    
    def __init__(
        self,
        num_nodes: int,
        in_channels: int,
        hidden_channels: int = 64,
        out_timesteps: int = 7,
        K: int = 3,
        dropout: float = 0.3
    ):
        """
        Args:
            num_nodes: Number of locations in graph
            in_channels: Number of input features per node
            hidden_channels: Hidden layer dimension
            out_timesteps: Number of future time steps to predict
            K: Chebyshev polynomial order
            dropout: Dropout rate
        """
        super(STGCNModel, self).__init__()
        
        self.num_nodes = num_nodes
        self.out_timesteps = out_timesteps
        
        # Two ST-Conv blocks
        self.st_conv1 = STConvBlock(
            in_channels=in_channels,
            spatial_channels=hidden_channels,
            out_channels=hidden_channels,
            num_nodes=num_nodes,
            K=K
        )
        
        self.st_conv2 = STConvBlock(
            in_channels=hidden_channels,
            spatial_channels=hidden_channels // 2,
            out_channels=hidden_channels // 2,
            num_nodes=num_nodes,
            K=K
        )
        
        # Fully connected output layer
        self.fc1 = nn.Linear(hidden_channels // 2, hidden_channels // 4)
        self.fc2 = nn.Linear(hidden_channels // 4, out_timesteps)
        
        self.dropout = nn.Dropout(dropout)
        
    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_weight: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Args:
            x: [batch, features, nodes, time_in]
            edge_index: [2, num_edges]
            edge_weight: [num_edges]
            
        Returns:
            [batch, nodes, time_out] - Predicted disease counts
        """
        # ST-Conv blocks
        x = self.st_conv1(x, edge_index, edge_weight)
        x = self.dropout(x)
        x = self.st_conv2(x, edge_index, edge_weight)
        x = self.dropout(x)
        
        # Take last time step
        x = x[:, :, :, -1]  # [batch, channels, nodes]
        x = x.permute(0, 2, 1)  # [batch, nodes, channels]
        
        # Fully connected layers
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.fc2(x)  # [batch, nodes, time_out]
        
        # ReLU to ensure non-negative predictions
        x = F.relu(x)
        
        return x


class STGCNForecaster:
    """
    High-level interface for disease outbreak forecasting.
    """
    
    def __init__(
        self,
        num_nodes: int,
        in_channels: int,
        hidden_channels: int = 64,
        forecast_horizon: int = 7,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Args:
            num_nodes: Number of locations
            in_channels: Feature dimension
            hidden_channels: Hidden layer size
            forecast_horizon: Days to forecast
            device: 'cuda' or 'cpu'
        """
        self.device = device
        self.forecast_horizon = forecast_horizon
        
        self.model = STGCNModel(
            num_nodes=num_nodes,
            in_channels=in_channels,
            hidden_channels=hidden_channels,
            out_timesteps=forecast_horizon
        ).to(device)
        
        self.optimizer = None
        self.criterion = nn.MSELoss()
        
        self.training_history = {
            'train_loss': [],
            'val_loss': [],
            'best_val_loss': float('inf')
        }
    
    def train_model(
        self,
        train_loader,
        val_loader,
        num_epochs: int = 100,
        learning_rate: float = 0.001,
        patience: int = 10
    ):
        """
        Train STGCN model.
        
        Args:
            train_loader: DataLoader for training data
            val_loader: DataLoader for validation data
            num_epochs: Maximum training epochs
            learning_rate: Initial learning rate
            patience: Early stopping patience
        """
        self.optimizer = torch.optim.Adam(
            self.model.parameters(),
            lr=learning_rate,
            weight_decay=1e-4
        )
        
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer,
            mode='min',
            factor=0.5,
            patience=5
        )
        
        best_val_loss = float('inf')
        patience_counter = 0
        
        for epoch in range(num_epochs):
            # Training
            self.model.train()
            train_loss = 0.0
            
            for batch in train_loader:
                batch = batch.to(self.device)
                
                self.optimizer.zero_grad()
                
                # Forward pass
                predictions = self.model(
                    batch.x.unsqueeze(0).permute(0, 2, 1, 3),
                    batch.edge_index,
                    batch.edge_attr.squeeze() if batch.edge_attr.dim() > 1 else batch.edge_attr
                )
                
                # Compute loss
                loss = self.criterion(predictions.squeeze(0), batch.y)
                
                # Backward pass
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 5.0)
                self.optimizer.step()
                
                train_loss += loss.item()
            
            avg_train_loss = train_loss / len(train_loader)
            
            # Validation
            self.model.eval()
            val_loss = 0.0
            
            with torch.no_grad():
                for batch in val_loader:
                    batch = batch.to(self.device)
                    
                    predictions = self.model(
                        batch.x.unsqueeze(0).permute(0, 2, 1, 3),
                        batch.edge_index,
                        batch.edge_attr.squeeze() if batch.edge_attr.dim() > 1 else batch.edge_attr
                    )
                    
                    loss = self.criterion(predictions.squeeze(0), batch.y)
                    val_loss += loss.item()
            
            avg_val_loss = val_loss / len(val_loader)
            
            # Learning rate scheduling
            scheduler.step(avg_val_loss)
            
            # Track history
            self.training_history['train_loss'].append(avg_train_loss)
            self.training_history['val_loss'].append(avg_val_loss)
            
            # Early stopping
            if avg_val_loss < best_val_loss:
                best_val_loss = avg_val_loss
                self.training_history['best_val_loss'] = best_val_loss
                patience_counter = 0
                self.save_model('models/stgcn_best.pt')
            else:
                patience_counter += 1
            
            if patience_counter >= patience:
                print(f"Early stopping at epoch {epoch}")
                break
            
            if epoch % 10 == 0:
                print(f"Epoch {epoch}: Train Loss={avg_train_loss:.4f}, Val Loss={avg_val_loss:.4f}")
    
    def predict(
        self,
        graph_data,
        return_confidence: bool = False
    ) -> np.ndarray:
        """
        Make predictions on new data.
        
        Args:
            graph_data: GraphData object
            return_confidence: Whether to return prediction intervals
            
        Returns:
            predictions: [num_nodes, forecast_horizon] or tuple if return_confidence
        """
        self.model.eval()
        
        with torch.no_grad():
            graph_data = graph_data.to(self.device)
            
            predictions = self.model(
                graph_data.x.unsqueeze(0).permute(0, 2, 1, 3),
                graph_data.edge_index,
                graph_data.edge_attr.squeeze() if graph_data.edge_attr.dim() > 1 else graph_data.edge_attr
            )
            
            predictions = predictions.squeeze(0).cpu().numpy()
        
        if not return_confidence:
            return predictions
        
        # Monte Carlo Dropout for uncertainty estimation
        self.model.train()  # Enable dropout
        mc_predictions = []
        
        for _ in range(20):  # 20 MC samples
            with torch.no_grad():
                pred = self.model(
                    graph_data.x.unsqueeze(0).permute(0, 2, 1, 3),
                    graph_data.edge_index,
                    graph_data.edge_attr.squeeze() if graph_data.edge_attr.dim() > 1 else graph_data.edge_attr
                )
                mc_predictions.append(pred.squeeze(0).cpu().numpy())
        
        mc_predictions = np.array(mc_predictions)
        
        # Compute confidence intervals
        mean_pred = np.mean(mc_predictions, axis=0)
        std_pred = np.std(mc_predictions, axis=0)
        
        lower_bound = mean_pred - 1.96 * std_pred  # 95% CI
        upper_bound = mean_pred + 1.96 * std_pred
        
        self.model.eval()
        
        return mean_pred, lower_bound, upper_bound
    
    def save_model(self, path: str):
        """Save model checkpoint"""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict() if self.optimizer else None,
            'training_history': self.training_history
        }, path)
    
    def load_model(self, path: str):
        """Load model checkpoint"""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        
        if checkpoint.get('optimizer_state_dict') and self.optimizer:
            self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        
        if checkpoint.get('training_history'):
            self.training_history = checkpoint['training_history']
    
    def evaluate(self, test_loader) -> dict:
        """
        Evaluate model performance.
        
        Returns:
            metrics: Dict with RMSE, MAE, MAPE
        """
        self.model.eval()
        
        all_predictions = []
        all_targets = []
        
        with torch.no_grad():
            for batch in test_loader:
                batch = batch.to(self.device)
                
                predictions = self.model(
                    batch.x.unsqueeze(0).permute(0, 2, 1, 3),
                    batch.edge_index,
                    batch.edge_attr.squeeze() if batch.edge_attr.dim() > 1 else batch.edge_attr
                )
                
                all_predictions.append(predictions.squeeze(0).cpu().numpy())
                all_targets.append(batch.y.cpu().numpy())
        
        predictions = np.concatenate(all_predictions, axis=0)
        targets = np.concatenate(all_targets, axis=0)
        
        # Compute metrics
        mse = np.mean((predictions - targets) ** 2)
        rmse = np.sqrt(mse)
        mae = np.mean(np.abs(predictions - targets))
        mape = np.mean(np.abs((targets - predictions) / (targets + 1e-8))) * 100
        
        return {
            'rmse': float(rmse),
            'mae': float(mae),
            'mape': float(mape),
            'r2': float(1 - mse / np.var(targets))
        }
