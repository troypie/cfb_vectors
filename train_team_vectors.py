
# python imports

from __future__ import annotations
import argparse
import os
import random
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import create_engine
import torch

from dataclasses import dataclass
from typing import Optional

# custom imports
import team_id_utils as utils



# ---- 1) Centralize defaults in one place ----
@dataclass(frozen=True)
class Config:
    engine: any = create_engine('postgresql+psycopg2://postgres:database1@localhost:5432/sports_data')
    input_data_path: str = 'ncaa_data' 
    output_path: str = 'result_data/vector_experiments'
    embedding_dim: int = 50
    epochs: int = 100



# Create results directory if it doesn't exist
def check_and_create_dir(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)
        print(f"Created directory: {directory}")

def prepare_data(games_df, team_name_to_id_map):
    """
    Prepare game data for training the Team2Vec model.
    
    Args:
        games_file: Path to the games CSV file
        teams_file: Path to the teams CSV file
        
    Returns:
        game_data: List of dictionaries with game information
        team_to_id: Dictionary mapping team names to team IDs
    """
    
    # Extract relevant information: team pairs and point differentials
    game_data = []
    for _, game in games_df.iterrows():
        home_team_id = team_name_to_id_map[game['home_team']]
        away_team_id = team_name_to_id_map[game['away_team']]
        home_score = game['home_score']
        away_score = game['away_score']
        
        point_diff = home_score - away_score
        
            
        game_data.append({
            'home_team': game['home_team'],
            'home_team_id': home_team_id,
            'away_team': game['away_team'],
            'away_team_id': away_team_id,
            'point_diff': point_diff
        })
    
    return game_data

def shuffle_key_order(input_dict):
    """Shuffle the order of keys in a dictionary."""

    new_keys = list(range(len(input_dict.keys())))
    random.shuffle(new_keys)

    shuffled_key_map = {old_key: new_key for new_key, old_key in zip(new_keys, input_dict.keys())}

    return shuffled_key_map

class Team2Vec(torch.nn.Module):
    """
    Neural network model for learning team embeddings based on game outcomes.
    """

    def __init__(self, num_teams, embedding_dim=6):
        super(Team2Vec, self).__init__()
        self.team_embeddings = torch.nn.Embedding(num_teams, embedding_dim)
        
    def forward(self, home_team_idx, away_team_idx):
        home_embedding = self.team_embeddings(home_team_idx)
        away_embedding = self.team_embeddings(away_team_idx)
        
        # Calculate predicted point differential based on distance between vectors
        return torch.sum(home_embedding - away_embedding, dim=1)
    

def train_team2vec(game_data, team_id_to_name_map, embedding_dim=50, epochs=100):
    """
    Train the Team2Vec model to generate team embeddings.
    
    Args:
        game_data: List of dictionaries with game information
        team_to_id: Dictionary mapping team names to team IDs
        embedding_dim: Dimension of the team embedding vectors
        epochs: Number of training epochs
        
    Returns:
        team_vectors: Dictionary mapping team IDs to embedding vectors
        model: Trained Team2Vec model
        loss_history: List of loss values during training
    """
    # randomizing team name to id, initially keys were in alphabet order by team name
    shuffled_id_map = shuffle_key_order(team_id_to_name_map)
    
    # Randomize team index and then turn into tensor, also turn point diff into a float tensor
    home_indices = torch.tensor([shuffled_id_map[game['home_team_id']] for game in game_data])
    away_indices = torch.tensor([shuffled_id_map[game['away_team_id']] for game in game_data])
    point_diffs = torch.tensor([game['point_diff'] for game in game_data], dtype=torch.float)
    
    # Initialize model
    model = Team2Vec(len(team_id_to_name_map), embedding_dim) #get total number of teams
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = torch.nn.MSELoss()
    
    # List to store loss values for plotting
    loss_history = []
    
    # Training loop
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        
        # Forward pass
        predicted_diffs = model(home_indices, away_indices)
        
        # Compute loss
        loss = loss_fn(predicted_diffs, point_diffs)
        
        # Save the loss for plotting
        loss_history.append(loss.item())
        
        # Backward pass
        loss.backward()
        optimizer.step()
        
        if epoch % 10 == 0:
            print(f"Epoch {epoch}, Loss: {loss.item()}")

    
    # Extract trained embeddings *!*!* ENSURE TEAM VECTORS ARE MAPPED TO CORRECT TEAM NAMES *!*!*
    team_vectors = {}
    with torch.no_grad():
        for orig_id, shuffled_id in shuffled_id_map.items():
            # tensors are assigned to shuffled ids, below gets each shuffled id's vector and the original id that it maps to
            # and then converts the original ids to team names
            team_vectors[team_id_to_name_map[orig_id]] = model.team_embeddings(torch.tensor([shuffled_id])).numpy()[0]
    
    return team_vectors, model, loss_history  
    

def plot_training_loss(loss_history, save_path=None):
    """
    Plot the training loss history.
    
    Args:
        loss_history: List of loss values during training
        save_path: Path to save the plot
    """
    plt.figure(figsize=(10, 6))
    plt.plot(loss_history)
    plt.title('Team2Vec Training Loss over Epochs')
    plt.xlabel('Epoch')
    plt.ylabel('Loss (MSE)')
    plt.grid(True)
    
    # Add a smoothed trend line
    if len(loss_history) > 10:
        window_size = min(30, len(loss_history) // 5)
        smoothed = pd.Series(loss_history).rolling(window=window_size, center=True).mean()
        plt.plot(smoothed, 'r--', linewidth=2, label=f'Moving Avg ({window_size} epochs)')
        plt.legend()
    
    # Save the plot if a path is provided
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Loss plot saved to {save_path}")
    
    plt.close()


def run_and_save_experiment(engine, input_data_path, output_path, embedding_dim, epochs):
    """
    Run a Team2Vec training experiment and save results.
    """
    
    # set and create result_dir if don't exist
    check_and_create_dir(output_path)    
    experiment_output_path = os.path.join(output_path, f'embedding_dim_{embedding_dim}_epochs_{epochs}')
    check_and_create_dir(experiment_output_path)


    # get training data
    team_id_df = utils.get_team_id_df_from_postgres('cfb_team_name_ids', engine)
    team_name_to_id_map = utils.get_team_name_to_id_map_from_df(team_id_df)
    team_id_to_name_map = utils.get_team_id_to_name_map_from_df(team_id_df)
    games_df = pd.read_csv(input_data_path)
    train_team_data = prepare_data(games_df, team_name_to_id_map)

    # train the model
    team_vectors, model, loss_history = train_team2vec(train_team_data, team_id_to_name_map, 
                                                       embedding_dim=embedding_dim, epochs=epochs)

    vector_file_name = f'/team2vec_embeddings_edim{embedding_dim}_epochs{epochs}.csv'
    team_vectors_df = pd.DataFrame.from_dict(team_vectors, orient='index')
    team_vectors_df.index.name = 'team_name'
    team_vectors_df.to_csv(experiment_output_path + vector_file_name)
    
    graph_file_name = f'/team2vec_training_loss_plot_edim{embedding_dim}_epochs{epochs}.png'
    plot_training_loss(loss_history, save_path=experiment_output_path + graph_file_name)
    print(f"Experiment results saved to {experiment_output_path}")
    print(f"Team graph saved to {graph_file_name}")
    print(f"Team vectors saved to {vector_file_name}")

    

# Env-var support (middle priority) 
def from_env(base: Config) -> Config:
    """Overlay environment variables on top of base Config."""
    return Config(
        input_path=os.getenv("MYTOOL_INPUT", base.input_path),
        output_path=os.getenv("MYTOOL_OUTPUT", base.output_path),
        threshold=float(os.getenv("MYTOOL_THRESHOLD", base.threshold)),
        verbose=(os.getenv("MYTOOL_VERBOSE", str(base.verbose)).lower() in {"1", "true", "yes", "y"}),
    )



# ---- Arg parsing only used in __main__ context ----
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="After recieiving these paramaters, I will train, plot the training of, and save team vectors. /n(..Said in a Monty Python character voice.)")
    p.add_argument("--engine", dest="engine", default=Config.engine, help="SQLAlchemy engine for Postgres connection (connection string)")
    p.add_argument("--input", dest="input_data_path", default=Config.input_data_path, help="Path to input data file")
    p.add_argument("--output", dest="output_path", default=Config.output_path, help="Path to output directory")
    p.add_argument("--embedding-dim", type=int, default=Config.embedding_dim, help="Dimension of team embedding vectors")
    p.add_argument("--epochs", type=int, default=Config.epochs, help="Number of training epochs")
    

def parse_cli(argv: Optional[list[str]] = None) -> Config:
    p = build_parser()
    ns = p.parse_args(argv)
    # CLI values override env and defaults; but we still want env as fallback for unspecified flags.
    # So we start with env-overlaid defaults, then apply CLI if provided.
    env_cfg = from_env(Config())
    return Config(
        engine=ns.engine if ns.engine is not None else env_cfg.engine,
        input_data_path=ns.input_data_path if ns.input_data_path is not None else env_cfg.input_data_path,
        output_path=ns.output_path if ns.output_path is not None else env_cfg.output_path,
        embedding_dim=ns.embedding_dim if ns.embedding_dim is not None else env_cfg.embedding_dim,
        epochs=ns.epochs if ns.epochs is not None else env_cfg.epochs
    )

# ---- Public entry point for programmatic use ----
def main(
    egine: Optional[any] = None,
    input_data_path: Optional[str] = None,
    output_path: Optional[str] = None,
    embedding_dim: Optional[int] = None,
    epochs: Optional[int] = None,
) -> None:
    """
    Programmatic entrypoint.

    Precedence:
      explicit args (if not None) >
      environment variables >
      code defaults
    """

    # base = Config()
    # env_cfg = from_env(base)

    # Apply programmatic overrides on top of env/defaults
    # cfg = Config(
    #     engine=engine if engine is not None else env_cfg.engine,
    #     input_data_path=input_data_path if input_data_path is not None else env_cfg.input_data_path,
    #     output_path=output_path if output_path is not None else env_cfg.output_path,
    #     embedding_dim=embedding_dim if embedding_dim is not None else env_cfg.embedding_dim,
    #     epochs=epochs if epochs is not None else env_cfg.epochs,
    # )

    # Now call the core logic
    # run_and_save_experiment(
    #     engine=cfg.engine,
    #     input_data_path=cfg.input_data_path,
    #     output_path=cfg.output_path,
    #     embedding_dim=cfg.embedding_dim,
    #     epochs=cfg.epochs,
    # )

    run_and_save_experiment(engine=engine,
                            inut_data_path=input_data_path,
                            output_path=output_path,
                            embedding_dim=embedding_dim,
                            epochs=epochs,
                            )

# ---- CLI entrypoint guarded to avoid side effects on import ----
if __name__ == "__main__":

    engine: any = create_engine('postgresql+psycopg2://postgres:database1@localhost:5432/sports_data')
    input_data_path: str = r'/Users/airconditioner/Documents/my_applications/AI_developed_apps/marchMadness/cfb_vectors/ncaa_data/ncaa_games_2025_scraped.csv'
    output_path: str = 'result_data/vector_experiments'
    embedding_dim = 50
    epochs = 100


    #cfg = parse_cli()   # reads CLI, overlays env, falls back to defaults
    # main(
    breakpoint()
    run_and_save_experiment(
        engine=engine,
        input_data_path=input_data_path,
        output_path=output_path,
        embedding_dim=embedding_dim,
        epochs=epochs,
    )

