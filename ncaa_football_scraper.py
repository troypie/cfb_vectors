#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
NCAA College Basketball Game Results Scraper
-------------------------------------------
This script scrapes game outcomes from NCAA.com for the current season
and saves them to a CSV file.
"""

import os
import sys
import time
import json
import re
import datetime
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
from selenium import webdriver

class NCAAScraper:
    """Scraper for college basketball data from NCAA.com."""
    fbs = True

    BASE_URL = "https://www.ncaa.com"
    FBS_URL = "https://www.ncaa.com/scoreboard/football/fbs"
    FCS_URL = "https://www.ncaa.com/scoreboard/football/fcs"

    if fbs: SCORES_URL = FBS_URL
    else: SCORES_URL = FCS_URL


    USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    def __init__(self, season="2025", output_dir="./ncaa_football_data", delay=1.0):
        """
        Initialize the NCAA scraper.
        
        Args:
            season: Season to scrape (format: YYYY-YY)
            output_dir: Directory to save output files
            delay: Delay between requests in seconds
        """
        self.season = season
        self.output_dir = output_dir
        self.delay = delay
            
        # Create output directory
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"Created output directory: {output_dir}")
    
    def _make_request(self, url, params=None):
        """
        Make a request to NCAA.com.
        
        Args:
            url: URL to request
            params: Query parameters
            
        Returns:
            Response object
        """
        try:
            response = requests.get(
                url,
                params=params,
                headers={"User-Agent": self.USER_AGENT}
            )
            time.sleep(self.delay)  # Be nice to the server
            return response
        except Exception as e:
            return None
    
    def scrape_games_for_week(self, week):
        """
        Scrape games for a specific date.
        
        Args:
            date: Date object
            
        Returns:
            List of game dictionaries
        """
        url = f"{self.SCORES_URL}/{self.season}/{week}"
        
        driver = webdriver.Chrome()
        driver.get(url)
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        games = soup.select('div.gamePod.gamePod-type-game.status-final')
        driver.quit()    
        
        if not games:
            return []

        games_data = []
        for container in games:
            try:
                # Extract teams
                teams = container.select('span.gamePod-game-team-name:not(.short)')
                if len(teams) < 2:
                    continue
                
                away_team = teams[0].text.strip()
                home_team = teams[1].text.strip()
                
                # Extract scores
                scores = container.select('.gamePod-game-team-score')
                away_score = None
                home_score = None
                
                if len(scores) >= 2:
                    try:
                        away_score = int(scores[0].text.strip())
                        home_score = int(scores[1].text.strip())
                    except (ValueError, TypeError):
                        # Game might not have started or scores aren't available
                        pass
                
                
                # Game info
                game_info = {
                    'season': self.season,
                    'week': week,
                    'away_team': away_team,
                    'home_team': home_team,
                    'away_score': away_score,
                    'home_score': home_score,
                }

                games_data.append(game_info)
                
            except Exception as e:
                print(f"Error parsing game container: {e}")
                continue
        
        print(f"Extracted {len(games)} games for week {week}")
        return games_data
    
    def scrape_season_games(self, start_week=1, end_week=15):
        """
        Scrape games for the entire season.
        
        Returns:
            DataFrame with game data
        """
        all_games = []
        current_week = start_week
        
        # Create a date range to iterate through
        week_range = []
        while current_week <= end_week:
            week_range.append(current_week)
            current_week += 1
        
        # Use a subset of dates for testing/development
        # date_range = date_range[:10]  # First 10 days
        
        for week in week_range:
            print(f"Extracting game into for week {week}")
            games = self.scrape_games_for_week(week)
            all_games.extend(games)
            
            print(f"Progress: Scraped {len(all_games)} games through week {week}")
        
        if not all_games:
            print("No games were found for the specified date range")
            return None
        
        # Convert to DataFrame
        games_df = pd.DataFrame(all_games)
        
        # Save to CSV
        output_file = os.path.join(self.output_dir, f"ncaa_games_{self.season}_scraped.csv")
        games_df.to_csv(output_file, index=False)
        print(f"Saved {len(games_df)} games to: {output_file}")
        
        return games_df
    
    def scrape_conference_standings(self):
        """
        Scrape current conference standings.
        
        Returns:
            DataFrame with standings data
        """
        url = "https://www.ncaa.com/standings/basketball-men/d1"
        
        print("Scraping conference standings...")
        
        response = self._make_request(url)
        if not response or response.status_code != 200:
            print(f"Error fetching standings: Status code {response.status_code if response else 'None'}")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all conference tables
        conference_tables = soup.select('.standings-conference')
        
        if not conference_tables:
            print("No conference standings tables found")
            return None
        
        print(f"Found {len(conference_tables)} conference standings tables")
        
        all_standings = []
        
        for conf_table in conference_tables:
            try:
                # Extract conference name
                conf_header = conf_table.select_one('.standings-conference-header-name')
                if not conf_header:
                    continue
                    
                conference_name = conf_header.text.strip()
                
                # Extract team rows
                team_rows = conf_table.select('tr.standings-team')
                
                for row in team_rows:
                    team_cells = row.select('td')
                    if len(team_cells) < 5:  # Need at least team name, conf W-L, overall W-L
                        continue
                    
                    team_name_cell = row.select_one('.standings-team-name')
                    team_name = team_name_cell.text.strip() if team_name_cell else "Unknown"
                    
                    # Extract record
                    conf_record = team_cells[1].text.strip() if len(team_cells) > 1 else ""
                    overall_record = team_cells[2].text.strip() if len(team_cells) > 2 else ""
                    
                    # Parse W-L record
                    conf_wins, conf_losses = 0, 0
                    overall_wins, overall_losses = 0, 0
                    
                    conf_match = re.search(r'(\d+)-(\d+)', conf_record)
                    if conf_match:
                        conf_wins = int(conf_match.group(1))
                        conf_losses = int(conf_match.group(2))
                    
                    overall_match = re.search(r'(\d+)-(\d+)', overall_record)
                    if overall_match:
                        overall_wins = int(overall_match.group(1))
                        overall_losses = int(overall_match.group(2))
                    
                    # Create standings entry
                    standings_entry = {
                        'conference': conference_name,
                        'team': team_name,
                        'conf_wins': conf_wins,
                        'conf_losses': conf_losses,
                        'overall_wins': overall_wins,
                        'overall_losses': overall_losses,
                        'conf_record': conf_record,
                        'overall_record': overall_record
                    }
                    
                    all_standings.append(standings_entry)
                
            except Exception as e:
                print(f"Error parsing conference table: {e}")
                continue
        
        if not all_standings:
            print("No standings data extracted")
            return None
        
        # Convert to DataFrame
        standings_df = pd.DataFrame(all_standings)
        
        # Save to CSV
        output_file = os.path.join(self.output_dir, f"ncaa_standings_{self.season}.csv")
        standings_df.to_csv(output_file, index=False)
        print(f"Saved standings for {len(standings_df)} teams to: {output_file}")
        
        return standings_df
    
    def get_team_mapping(self, games_df):
        """
        Create a mapping of team names to standardized IDs.
        
        Args:
            games_df: DataFrame with game data
            
        Returns:
            DataFrame with team mapping
        """
        if games_df is None or games_df.empty:
            return None
        
        # Extract unique team names
        home_teams = games_df['home_team'].unique()
        away_teams = games_df['away_team'].unique()
        all_teams = list(set(list(home_teams) + list(away_teams)))
        
        print(f"Found {len(all_teams)} unique teams")
        
        # Create team ID mapping - slugify team names
        team_mapping = []
        
        for team_name in all_teams:
            team_id = team_name.lower().replace(' ', '-').replace('&', 'and')
            team_id = re.sub(r'[^a-z0-9-]', '', team_id)
            
            team_mapping.append({
                'team_name': team_name,
                'team_id': team_id
            })
        
        team_df = pd.DataFrame(team_mapping)
        
        # Save to CSV
        output_file = os.path.join(self.output_dir, f"ncaa_teams_{self.season}.csv")
        team_df.to_csv(output_file, index=False)
        print(f"Saved {len(team_df)} teams to: {output_file}")
        
        return team_df
    
    def prepare_ml_features(self, games_df, team_df):
        """
        Prepare features for machine learning.
        
        Args:
            games_df: DataFrame with game data
            team_df: DataFrame with team mapping
            
        Returns:
            DataFrame with features for ML
        """
        if games_df is None or games_df.empty:
            return None
        
        print("Preparing features for machine learning...")
        
        # Filter to completed games only
        completed_games = games_df[games_df['winner'].notna()].copy()
        
        if completed_games.empty:
            print("No completed games found")
            return None
        
        print(f"Found {len(completed_games)} completed games")
        
        # Convert date to datetime
        completed_games['date'] = pd.to_datetime(completed_games['date'])
        
        # Sort games by date
        completed_games = completed_games.sort_values('date')
        
        # Create team ID mapping dictionary
        team_id_mapping = dict(zip(team_df['team_name'], team_df['team_id']))
        
        # Add team IDs
        completed_games['home_team_id'] = completed_games['home_team'].map(team_id_mapping)
        completed_games['away_team_id'] = completed_games['away_team'].map(team_id_mapping)
        
        # Add binary outcome (1 if home team wins, 0 if away team wins)
        completed_games['home_win'] = (completed_games['winner'] == completed_games['home_team']).astype(int)
        
        # Calculate performance metrics for each team
        team_stats = {}
        
        for team_id in team_id_mapping.values():
            team_stats[team_id] = {
                'games_played': 0,
                'wins': 0,
                'losses': 0,
                'points_for': [],
                'points_against': [],
                'last_5_results': []  # 1 for win, 0 for loss
            }
        
        # Iterate through games chronologically to build up team stats
        ml_features = []
        
        for idx, game in completed_games.iterrows():
            home_id = game['home_team_id']
            away_id = game['away_team_id']
            
            # Extract current stats for both teams before this game
            home_stats = {
                'avg_points_for': np.mean(team_stats[home_id]['points_for']) if team_stats[home_id]['points_for'] else 0,
                'avg_points_against': np.mean(team_stats[home_id]['points_against']) if team_stats[home_id]['points_against'] else 0,
                'win_pct': team_stats[home_id]['wins'] / team_stats[home_id]['games_played'] if team_stats[home_id]['games_played'] > 0 else 0,
                'games_played': team_stats[home_id]['games_played'],
                'last_5_win_pct': np.mean(team_stats[home_id]['last_5_results'][-5:]) if team_stats[home_id]['last_5_results'] else 0
            }
            
            away_stats = {
                'avg_points_for': np.mean(team_stats[away_id]['points_for']) if team_stats[away_id]['points_for'] else 0,
                'avg_points_against': np.mean(team_stats[away_id]['points_against']) if team_stats[away_id]['points_against'] else 0,
                'win_pct': team_stats[away_id]['wins'] / team_stats[away_id]['games_played'] if team_stats[away_id]['games_played'] > 0 else 0,
                'games_played': team_stats[away_id]['games_played'],
                'last_5_win_pct': np.mean(team_stats[away_id]['last_5_results'][-5:]) if team_stats[away_id]['last_5_results'] else 0
            }
            
            # Create features for this game
            game_features = {
                'game_date': game['date'],
                'home_team': game['home_team'],
                'away_team': game['away_team'],
                'home_team_id': home_id,
                'away_team_id': away_id,
                'home_rank': game['home_rank'],
                'away_rank': game['away_rank'],
                'home_score': game['home_score'],
                'away_score': game['away_score'],
                'home_win': game['home_win'],
                
                # Team performance features
                'home_avg_points_for': home_stats['avg_points_for'],
                'home_avg_points_against': home_stats['avg_points_against'],
                'home_win_pct': home_stats['win_pct'],
                'home_games_played': home_stats['games_played'],
                'home_last_5_win_pct': home_stats['last_5_win_pct'],
                
                'away_avg_points_for': away_stats['avg_points_for'],
                'away_avg_points_against': away_stats['avg_points_against'],
                'away_win_pct': away_stats['win_pct'],
                'away_games_played': away_stats['games_played'],
                'away_last_5_win_pct': away_stats['last_5_win_pct'],
            }
            
            ml_features.append(game_features)
            
            # Update team stats after this game
            home_won = game['home_win'] == 1
            
            # Update home team stats
            team_stats[home_id]['games_played'] += 1
            team_stats[home_id]['wins'] += 1 if home_won else 0
            team_stats[home_id]['losses'] += 0 if home_won else 1
            team_stats[home_id]['points_for'].append(game['home_score'])
            team_stats[home_id]['points_against'].append(game['away_score'])
            team_stats[home_id]['last_5_results'].append(1 if home_won else 0)
            
            # Update away team stats
            team_stats[away_id]['games_played'] += 1
            team_stats[away_id]['wins'] += 0 if home_won else 1
            team_stats[away_id]['losses'] += 1 if home_won else 0
            team_stats[away_id]['points_for'].append(game['away_score'])
            team_stats[away_id]['points_against'].append(game['home_score'])
            team_stats[away_id]['last_5_results'].append(0 if home_won else 1)
        
        # Convert to DataFrame
        ml_df = pd.DataFrame(ml_features)
        
        # Save to CSV
        output_file = os.path.join(self.output_dir, f"ncaa_ml_features_{self.season}.csv")
        ml_df.to_csv(output_file, index=False)
        print(f"Saved {len(ml_df)} game features to: {output_file}")
        
        return ml_df


def main():
    """Main function to run the NCAA.com scraper."""
    import argparse
    import numpy as np
    
    parser = argparse.ArgumentParser(description='NCAA College Basketball Data Scraper')
    parser.add_argument('--season', type=str, default='2023-24', help='Season to scrape (format: YYYY-YY)')
    parser.add_argument('--output-dir', type=str, default='./ncaa_data', help='Directory to save output files')
    parser.add_argument('--delay', type=float, default=1.0, help='Delay between requests (seconds)')
    parser.add_argument('--scrape-games', action='store_true', help='Scrape game results')
    parser.add_argument('--scrape-standings', action='store_true', help='Scrape conference standings')
    parser.add_argument('--prepare-ml', action='store_true', help='Prepare features for machine learning')
    parser.add_argument('--all', action='store_true', help='Perform all scraping actions')
    
    args = parser.parse_args()
    
    # Set absolute path for output directory
    output_dir = os.path.abspath(args.output_dir)
    print(f"Data will be saved to: {output_dir}")
    
    # Initialize scraper
    scraper = NCAAScraper(
        season=args.season,
        output_dir=output_dir,
        delay=args.delay
    )
    
    # Determine what to scrape
    if args.all:
        args.scrape_games = True
        args.scrape_standings = True
        args.prepare_ml = True
    
    # Default to scraping games if nothing specified
    if not (args.scrape_games or args.scrape_standings or args.prepare_ml):
        args.scrape_games = True
    
    # Scrape data
    games_df = None
    team_df = None
    
    if args.scrape_games:
        print("\n=== Scraping Game Results ===")
        games_df = scraper.scrape_season_games()
        
        if games_df is not None:
            team_df = scraper.get_team_mapping(games_df)
    
    if args.scrape_standings:
        print("\n=== Scraping Conference Standings ===")
        standings_df = scraper.scrape_conference_standings()
    
    if args.prepare_ml and games_df is not None and team_df is not None:
        print("\n=== Preparing ML Features ===")
        ml_df = scraper.prepare_ml_features(games_df, team_df)
    
    print("\nScraping completed successfully!")

if __name__ == "__main__":
    main()



