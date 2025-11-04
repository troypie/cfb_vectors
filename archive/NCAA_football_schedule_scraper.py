# python libraries
import os
import requests
import time
import json
import re

from selenium import webdriver
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup


class NCAA_football_schedule_scraper:
    """Scraper for college basketball data from NCAA.com."""
    fbs = True

    # full url example: https://www.espn.com/college-football/schedule/_/week/12/year/2025/
    BASE_URL = "https://www.espn.com/college-football/schedule/_/"
    


    USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    def __init__(self, season="2025", output_dir="./ncaa_football_schedule_data", delay=1.0):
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
            # Delay so the surver doesn't boot us for too many requests/time
            time.sleep(self.delay)  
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
        url = f"{self.BASE_URL}week/{week}/year/{self.season}/"
        
        options = webdriver.ChromeOptions()
        options.add_argument("--headless")
        driver = webdriver.Chrome(options=options)
        
        driver.get(url)
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        breakpoint()


        #games = soup.select("table.Table tbody tr")
        games = soup.select('li.game-item')

        for game in games:
            match_div = game.select_one("span.Table_Team.away")  # or .home for home team
            if match_div:
                full_text = match_div.get_text(strip=True)
                teams = full_text.replace(match_div.select_one("a").get_text(strip=True), "").strip()

    '''
        games = soup.select("table.Table tbody tr")

        
        for game in games: 
            match_div = game.select_one("div.matchTeams")
            teams = [a.get_text(strip=True) for a in match_div.select("a")]

            # Extract game time from date__col
            time_tag = game.select_one("td.date__col a")
            game_time = time_tag.get_text(strip=True) if time_tag else None
            '''

           

def get_games_for_week_espn_api():

    url = "https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard"
    params = {
        "week": 12,
        "year": 2025
    }

    response = requests.get(url, params=params)
    data = response.json()

    # Extract game info
    for event in data.get("events", []):
        game_date = event.get("date")
        competitors = event.get("competitions", [])[0].get("competitors", [])
        
        home_team = next((team["team"]["fullName"] for team in competitors if team["homeAway"] == "home"), None)
        away_team = next((team["team"]["fullName"] for team in competitors if team["homeAway"] == "away"), None)
        
        print(f"Date: {game_date}, Home: {home_team}, Away: {away_team}")



if __name__ == "__main__":
    
    scraper = NCAA_football_schedule_scraper(season="2025", delay=1.0)
    week = 12
    breakpoint()
    games = scraper.scrape_games_for_week(week)
    for game in games:
        print(game)
        
