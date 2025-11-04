import pandas as pd
from sqlalchemy import create_engine


# run in command line via: # python -m pdb team_id_utils.py


def make_unique_team_ids_from_csv(csv_path):
    """Generate unique team IDs from the games CSV."""
    games_df = pd.read_csv(csv_path)
    home_teams = games_df['home_team'].unique().tolist()
    away_teams = games_df['away_team'].unique().tolist()
    all_teams = set(home_teams + away_teams)
    
    team_id_map = {team: idx + 1 for idx, team in enumerate(sorted(all_teams))}
    return team_id_map

def format_team_id_map_as_dataframe(team_id_map):
    """Format the team ID map as a DataFrame."""
    team_id_df = pd.DataFrame(list(team_id_map.items()), columns=['standard_name', 'name_id'])
    return team_id_df

def input_dataframe_to_postgres_table(df, table_name, engine):
    """Input a DataFrame into a PostgreSQL table."""
    df.to_sql(table_name, engine, if_exists='append', index=False)
    print(f"DataFrame successfully written to table '{table_name}'.")

def get_team_id_df_from_postgres(table_name, engine):
    """Retrieve the team ID map from a PostgreSQL table."""
    query = f"SELECT standard_name, name_id FROM {table_name};"
    team_id_df = pd.read_sql(query, engine)
    return team_id_df

def get_team_name_to_id_map_from_df(team_id_df):
    """Convert team ID DataFrame to a dictionary map with team names as keys."""
    team_id_map = dict(zip(team_id_df['standard_name'], team_id_df['name_id']))
    return team_id_map

def get_team_id_to_name_map_from_df(team_id_df):
    """Convert team ID DataFrame to a dictionary map with team ids as keys."""
    team_id_map = dict(zip(team_id_df['name_id'], team_id_df['standard_name']))
    return team_id_map

def main():
    csv_path = r'/Users/airconditioner/Documents/my_applications/AI_developed_apps/marchMadness/cfb_vectors/ncaa_data/ncaa_games_2025_scraped.csv'

    engine = create_engine('postgresql+psycopg2://postgres:database1@localhost:5432/sports_data')

    team_id_map = make_unique_team_ids_from_csv(csv_path)
    team_id_df = format_team_id_map_as_dataframe(team_id_map)
    input_dataframe_to_postgres_table(team_id_df, 'cfb_team_name_ids', engine)

    print('done')

if __name__ == "__main__":
    main()