#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Run Script for NCAA Football Data Scraper
--------------------------------------------------
This script provides a menu interface to run the NCAA.com scraper.
"""

import os
from ncaa_football_scraper import NCAAScraper
import sys
import subprocess

def fetch_data_cmd(cmd, choice, default_output, season):
    """Execute the scraping command and display results."""
    # Run the command and display output in real-time
    process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        
    # Process choice
    if choice == "1":
        # Scrape game results
        cmd = f"python ncaa_football_scraper.py --season {season} --output-dir \"{default_output}\" --scrape-games"
        
    elif choice == "2":
        # Scrape standings
        cmd = f"python ncaa_football_scraper.py --season {season} --output-dir \"{default_output}\" --scrape-standings"
    
    elif choice == "3":
        # Prepare ML features
        cmd = f"python ncaa_football_scraper.py --season {season} --output-dir \"{default_output}\" --scrape-games --prepare-ml"
    
    elif choice == "4":
        # Do everything
        cmd = f"python ncaa_football_scraper.py --season {season} --output-dir \"{default_output}\" --all"
    
    elif choice == "5":
        # Exit
        print("Exiting.")
        sys.exit(0)
    
    else:
        print("Invalid choice. Exiting.")
        sys.exit(1)

    try:
            # Run the command and display output in real-time
            #process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            

            # Print output in real-time
            for line in iter(process.stdout.readline, ''):
                print(line, end='')
            
            # Wait for process to complete
            process.wait()
            
            if process.returncode == 0:
                print("\nCommand completed successfully!")
                
                # List all created files
                print("\nFiles created:")
                for filename in os.listdir(default_output):
                    if filename.startswith(f"ncaa_{season}") or filename.startswith(f"ncaa_ml_features_{season}"):
                        file_path = os.path.join(default_output, filename)
                        file_size = os.path.getsize(file_path) / 1024  # Convert to KB
                        print(f"✓ {filename} - {file_size:.1f} KB")
                
                print(f"\nTo access the data files, look in: {default_output}")
            else:
                print(f"\nError: Command failed with return code {process.returncode}")
                
    except Exception as e:
            print(f"\nError executing command: {e}")
            sys.exit(1)



def main():
    """Run the NCAA.com football scraper."""
    print("NCAA College Football Data Collection Tool")
    print("==========================================")
    
    # Check if ncaa_scraper.py exists
    #if not os.path.exists("ncaa_football_scraper.py"):
    #    print("Error: ncaa_scraper.py not found in current directory.")
    #    print("Please save the scraper script first.")
    #    sys.exit(1)
    
    # Get current directory for saving data
    current_dir = os.getcwd()
    default_output = os.path.join(current_dir, "ncaa_data")
    
    # Create output directory if it doesn't exist
    if not os.path.exists(default_output):
        os.makedirs(default_output)
        print(f"Created output directory: {default_output}")
    
    print(f"\nData will be saved to: {default_output}")
    
    # Menu options
    print("\nWhat would you like to do?")
    print("1. Scrape current season's game results")
    print("2. Scrape conference standings")
    print("3. Prepare data for machine learning (requires game data)")
    print("4. All of the above")
    print("5. Exit")
    
    choice = input("\nEnter your choice (1-5): ")
    
    # Default season - current season
    default_season = "2025"  # Adjust based on current date if needed
    season = input(f"\nEnter season to scrape (default: {default_season}): ") or default_season
    
    default_start_week = 1
    start_week = int(input(f"\nEnter start week to scrape (default: {default_start_week}): ") or default_start_week)

    default_end_week = 15
    end_week = int(input(f"\nEnter end week to scrape (default: {default_end_week}): ") or default_end_week)

    # Ask about request delay
    delay = input("\nEnter delay between requests in seconds (default: 30 seconds): ") or 30
    delay = int(float(delay))

    scraper = NCAAScraper(season=season, output_dir=default_output, delay=delay)
    # Process choice
    if choice == "1":
        # Scrape game results
        scraper.scrape_season_games(start_week, end_week)
        
    elif choice == "2":
        # Scrape standings
        scraper.scrape_conference_standings()
    
    elif choice == "3":
        # Prepare ML features
        scraper.prepare_ml_features()
    
    elif choice == "4":
        # Do everything
        scraper.scrape_season_games()
        scraper.scrape_conference_standings()
        scraper.prepare_ml_features()
    
    elif choice == "5":
        # Exit
        print("Exiting.")
        sys.exit(0)
    
    else:
        print("Invalid choice. Exiting.")
        sys.exit(1)
    
    

if __name__ == "__main__":
    main()