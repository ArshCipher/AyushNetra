"""
Train STGCN Model for Outbreak Forecasting (Week 2-3)

Trains spatiotemporal GNN on IDSP surveillance data.
Target: RMSE < 15% on 7-day forecast
"""

import torch
import numpy as np
import pandas as pd
from torch.utils.data import Dataset, DataLoader
from pathlib import Path
import argparse
from datetime import datetime, timedelta

from modules.outbreaknet.forecast import STGCNForecaster, create_graph_from_dataframe


class DiseaseDataset(Dataset):
    """Dataset for disease surveillance data"""
    
    def __init__(self, graph_data_list):
        self.graphs = graph_data_list
    
    def __len__(self):
        return len(self.graphs)
    
    def __getitem__(self, idx):
        return self.graphs[idx]


def load_idsp_data(file_path: str) -> pd.DataFrame:
    """
    Load IDSP surveillance data.
    
    Expected columns:
    - date: Date of report
    - location_id: Location identifier
    - latitude, longitude: Coordinates
    - population: Population
    - disease: Disease name
    - count: Number of cases
    - vata_prop, pitta_prop, kapha_prop: Prakriti distribution
    - climate_zone: Climate classification
    """
    df = pd.read_csv(file_path, parse_dates=['date'])
    
    print(f"✅ Loaded {len(df)} records")
    print(f"   Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"   Locations: {df['location_id'].nunique()}")
    print(f"   Diseases: {', '.join(df['disease'].unique())}")
    
    return df


def create_synthetic_idsp_data(
    n_locations: int = 50,
    n_days: int = 365,
    diseases: list = ['Ashmari', 'Amavata', 'Prameha']
) -> pd.DataFrame:
    """
    Generate synthetic IDSP data for testing.
    
    Use this if you don't have real IDSP data yet.
    """
    print("Generating synthetic IDSP data...")
    
    # Random Indian locations (approximate coordinates)
    locations = []
    for i in range(n_locations):
        loc = {
            'location_id': f'LOC_{i:03d}',
            'latitude': np.random.uniform(8, 35),  # India latitude range
            'longitude': np.random.uniform(68, 97),  # India longitude range
            'population': int(np.random.lognormal(11, 1)),  # 10k-500k
            'vata_prop': np.random.dirichlet([1, 1, 1])[0],
            'pitta_prop': np.random.dirichlet([1, 1, 1])[1],
            'kapha_prop': np.random.dirichlet([1, 1, 1])[2],
            'climate_zone': np.random.choice(['tropical', 'subtropical', 'temperate', 'arid'])
        }
        locations.append(loc)
    
    # Generate time series for each location and disease
    data = []
    start_date = datetime(2023, 1, 1)
    
    for loc in locations:
        for disease in diseases:
            # Base rate depends on population
            base_rate = loc['population'] / 100000 * np.random.uniform(10, 50)
            
            for day in range(n_days):
                date = start_date + timedelta(days=day)
                
                # Seasonal pattern
                seasonal = 1 + 0.3 * np.sin(2 * np.pi * day / 365)
                
                # Random noise
                noise = np.random.normal(1, 0.2)
                
                # Count (Poisson distributed)
                count = int(np.random.poisson(base_rate * seasonal * noise))
                
                data.append({
                    'date': date,
                    'location_id': loc['location_id'],
                    'latitude': loc['latitude'],
                    'longitude': loc['longitude'],
                    'population': loc['population'],
                    'disease': disease,
                    'count': count,
                    'vata_prop': loc['vata_prop'],
                    'pitta_prop': loc['pitta_prop'],
                    'kapha_prop': loc['kapha_prop'],
                    'climate_zone': loc['climate_zone']
                })
    
    df = pd.DataFrame(data)
    
    print(f"✅ Generated {len(df)} records")
    print(f"   {n_locations} locations × {len(diseases)} diseases × {n_days} days")
    
    return df


def prepare_training_data(
    df: pd.DataFrame,
    disease: str,
    lookback_days: int = 14,
    forecast_days: int = 7
):
    """Prepare graph data for training"""
    
    # Filter disease
    disease_df = df[df['disease'] == disease].copy()
    
    # Get unique dates
    dates = sorted(disease_df['date'].unique())
    
    # Create sliding windows
    graphs = []
    
    for i in range(len(dates) - lookback_days - forecast_days):
        # Get date range for this window
        window_start = dates[i]
        window_end = dates[i + lookback_days + forecast_days]
        
        window_df = disease_df[
            (disease_df['date'] >= window_start) &
            (disease_df['date'] < window_end)
        ]
        
        try:
            graph_data = create_graph_from_dataframe(
                window_df,
                disease=disease,
                lookback_days=lookback_days,
                forecast_days=forecast_days
            )
            graphs.append(graph_data)
        except:
            # Skip windows with insufficient data
            continue
    
    return graphs


def train_stgcn_model(
    train_loader,
    val_loader,
    num_nodes: int,
    in_channels: int,
    n_epochs: int = 100,
    device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
):
    """Train STGCN model"""
    
    print("\nInitializing STGCN model...")
    forecaster = STGCNForecaster(
        num_nodes=num_nodes,
        in_channels=in_channels,
        hidden_channels=64,
        forecast_horizon=7,
        device=device
    )
    
    print(f"Device: {device}")
    print(f"Model parameters: {sum(p.numel() for p in forecaster.model.parameters()):,}")
    
    # Train
    forecaster.train_model(
        train_loader=train_loader,
        val_loader=val_loader,
        num_epochs=n_epochs,
        learning_rate=0.001,
        patience=10
    )
    
    return forecaster


def evaluate_forecast(forecaster, test_loader):
    """Evaluate forecasting performance"""
    
    metrics = forecaster.evaluate(test_loader)
    
    print("\n" + "=" * 50)
    print("Test Set Evaluation")
    print("=" * 50)
    print(f"RMSE:  {metrics['rmse']:.4f}")
    print(f"MAE:   {metrics['mae']:.4f}")
    print(f"MAPE:  {metrics['mape']:.2f}%")
    print(f"R²:    {metrics['r2']:.4f}")
    
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Train STGCN outbreak forecasting model")
    parser.add_argument('--data', type=str, help='Path to IDSP CSV data')
    parser.add_argument('--disease', type=str, default='Ashmari', help='Disease to forecast')
    parser.add_argument('--synthetic', action='store_true', help='Use synthetic data')
    parser.add_argument('--epochs', type=int, default=100, help='Training epochs')
    parser.add_argument('--output', type=str, default='models/stgcn_best.pt', help='Output model path')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("STGCN Outbreak Forecasting Model Training")
    print("=" * 60)
    
    # Load data
    if args.synthetic or not args.data:
        print("\nUsing SYNTHETIC data (for testing)")
        df = create_synthetic_idsp_data(n_locations=50, n_days=400)
    else:
        print(f"\nLoading real data from {args.data}")
        df = load_idsp_data(args.data)
    
    # Prepare graph data
    print(f"\nPreparing graph data for {args.disease}...")
    graphs = prepare_training_data(df, args.disease)
    
    print(f"✅ Created {len(graphs)} graph samples")
    
    # Split data
    train_size = int(0.7 * len(graphs))
    val_size = int(0.15 * len(graphs))
    
    train_graphs = graphs[:train_size]
    val_graphs = graphs[train_size:train_size + val_size]
    test_graphs = graphs[train_size + val_size:]
    
    print(f"   Train: {len(train_graphs)}")
    print(f"   Val:   {len(val_graphs)}")
    print(f"   Test:  {len(test_graphs)}")
    
    # Create data loaders
    train_loader = DataLoader(
        DiseaseDataset(train_graphs),
        batch_size=1,
        shuffle=True
    )
    
    val_loader = DataLoader(
        DiseaseDataset(val_graphs),
        batch_size=1,
        shuffle=False
    )
    
    test_loader = DataLoader(
        DiseaseDataset(test_graphs),
        batch_size=1,
        shuffle=False
    )
    
    # Get dimensions from first graph
    sample_graph = train_graphs[0]
    num_nodes = sample_graph.x.shape[1]  # Number of locations
    in_channels = sample_graph.x.shape[2]  # Feature dimension
    
    print(f"\nGraph structure:")
    print(f"   Nodes (locations): {num_nodes}")
    print(f"   Features per node: {in_channels}")
    print(f"   Forecast horizon: 7 days")
    
    # Train model
    forecaster = train_stgcn_model(
        train_loader,
        val_loader,
        num_nodes=num_nodes,
        in_channels=in_channels,
        n_epochs=args.epochs
    )
    
    # Evaluate
    metrics = evaluate_forecast(forecaster, test_loader)
    
    # Save model
    forecaster.save_model(args.output)
    print(f"\n✅ Model saved to: {args.output}")
    
    # Check target
    rmse_percentage = (metrics['rmse'] / df[df['disease'] == args.disease]['count'].mean()) * 100
    
    print("\n" + "=" * 60)
    if rmse_percentage < 15:
        print(f"🎉 TARGET ACHIEVED! RMSE = {rmse_percentage:.1f}% < 15%")
        print("✅ Model ready for deployment")
    else:
        print(f"⚠️  Target not met. RMSE = {rmse_percentage:.1f}% ≥ 15%")
        print("📝 Recommendations:")
        print("   1. Collect more historical data (2+ years)")
        print("   2. Increase hidden_channels to 128")
        print("   3. Add more temporal features (holidays, weather)")
        print("   4. Train for more epochs (200-300)")
    print("=" * 60)


if __name__ == "__main__":
    main()
