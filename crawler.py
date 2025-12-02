import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import os
import logging
import time
import yaml

# Configure logging with UTF-8 encoding for Vietnamese characters
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("crawler.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class VietlottCrawler:
    DATA_DIR = "data"

    def __init__(self, game_config=None, config_path="config.yaml"):
        """
        Initialize crawler for a specific lottery game.
        
        Args:
            game_config: Dict with game-specific settings (name, url, data_file, etc.)
            config_path: Path to main config file
        """
        self.config = self._load_config(config_path)
        
        # If game_config not provided, use first game from config
        if game_config is None:
            games = self.config.get('lottery_games', [])
            if not games:
                raise ValueError("No lottery games configured in config.yaml")
            game_config = games[0]
        
        self.game_config = game_config
        self.game_name = game_config.get('name', 'Unknown')
        self.base_url = game_config.get('source_url')
        self.table_class = game_config.get('table_class', 'table-mini-result')
        
        output_file = os.path.basename(game_config.get('data_file', 'results.csv'))
        self.output_path = os.path.join(self.DATA_DIR, output_file)
        os.makedirs(self.DATA_DIR, exist_ok=True)

    def _load_config(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logging.warning(f"Config file {path} not found. Using defaults.")
            return {}

    def get_date_range(self):
        # Default defaults
        start_date = "01-08-2017"
        end_date = datetime.now().strftime("%d-%m-%Y")

        # Check for global crawl config
        if self.config and 'crawl' in self.config:
            c_conf = self.config['crawl']
            if c_conf.get('start_date'):
                start_date = c_conf['start_date']
            
            conf_end = c_conf.get('end_date')
            if conf_end == 'current':
                end_date = datetime.now().strftime("%d-%m-%Y")
            elif conf_end:
                end_date = conf_end
        
        return start_date, end_date

    def fetch_html(self, start_date, end_date):
        params = {
            "datef": start_date,
            "datet": end_date
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        logging.info(f"[{self.game_name}] Fetching data from {start_date} to {end_date}...")
        
        try:
            # Polite delay
            time.sleep(1) 
            response = requests.get(self.base_url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logging.error(f"[{self.game_name}] Network error: {e}")
            return None

    def parse_html(self, html):
        if not html:
            return []

        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', class_=self.table_class)
        
        if not table:
            logging.error(f"[{self.game_name}] Result table not found in HTML (class: {self.table_class}).")
            return []

        rows = table.find('tbody').find_all('tr')
        data = []

        for row in rows:
            try:
                cols = row.find_all('td')
                if not cols:
                    continue

                # Parse Date
                date_str_full = cols[0].get_text(strip=True)
                date_str = date_str_full.split(',')[-1].strip()
                
                # Parse Numbers
                balls = cols[1].find_all('span', class_='home-mini-whiteball')
                numbers = [int(b.get_text(strip=True)) for b in balls]
                
                if not numbers:
                    continue

                # Parse Jackpots - handle Vietnamese billion suffix "Tỷ"
                try:
                    jp1_str = cols[2].get_text(strip=True).split('≈')[0].strip()
                    # Remove "Tỷ" and any other non-numeric characters except dots
                    jp1_str = jp1_str.replace('Tỷ', '').replace('.', '').strip()
                    jp1 = int(jp1_str) if jp1_str.isdigit() else 0
                except (ValueError, IndexError):
                    jp1 = 0
                
                try:
                    jp2_str = cols[3].get_text(strip=True).split('≈')[0].strip()
                    jp2_str = jp2_str.replace('Tỷ', '').replace('.', '').strip()
                    jp2 = int(jp2_str) if jp2_str.isdigit() else 0
                except (ValueError, IndexError):
                    jp2 = 0

                main_numbers = numbers[:-1]
                bonus_number = numbers[-1]

                entry = {
                    'date': date_str,
                    'jackpot1': jp1,
                    'jackpot2': jp2,
                    'bonus': bonus_number
                }
                
                for i, n in enumerate(main_numbers):
                    entry[f'n{i+1}'] = n
                
                data.append(entry)

            except (ValueError, IndexError) as e:
                logging.warning(f"Error parsing row: {e}")
                continue
        
        return data

    def save_to_csv(self, data):
        if not data:
            logging.warning(f"[{self.game_name}] No data to save.")
            return

        df = pd.DataFrame(data)
        # Sort by date if needed, but source usually gives latest first.
        # Let's ensure date format is consistent for sorting if we wanted to.
        
        df.to_csv(self.output_path, index=False)
        logging.info(f"[{self.game_name}] Successfully saved {len(df)} records to {self.output_path}")

    def run(self):
        start_date, end_date = self.get_date_range()
        html = self.fetch_html(start_date, end_date)
        data = self.parse_html(html)
        self.save_to_csv(data)

def run_crawler(config=None):
    # Wrapper for backward compatibility or external calls
    crawler = VietlottCrawler()
    # If config is passed directly, we might want to override, 
    # but for now the class loads it.
    crawler.run()

def run_all_crawlers(config_path="config.yaml"):
    """Crawl data for all configured lottery games."""
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logging.error(f"Config file {config_path} not found.")
        return
    
    games = config.get('lottery_games', [])
    if not games:
        logging.warning("No lottery games configured.")
        return
    
    logging.info(f"Starting crawl for {len(games)} lottery game(s)...")
    
    for game in games:
        try:
            crawler = VietlottCrawler(game_config=game, config_path=config_path)
            crawler.run()
        except Exception as e:
            logging.error(f"Error crawling {game.get('name', 'Unknown')}: {e}")
    
    logging.info("All crawlers completed.")
    
    # Run verification
    import subprocess
    import sys
    logging.info("Starting prediction verification...")
    try:
        subprocess.run([sys.executable, "scripts/verify_predictions.py"], check=True)
    except Exception as e:
        logging.error(f"Error running verification: {e}")

if __name__ == "__main__":
    # By default, crawl all games
    run_all_crawlers()
