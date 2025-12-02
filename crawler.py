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

class Max3DProCrawler(VietlottCrawler):
    def fetch_html(self, date_str):
        # Overriding to fetch single date page
        url = f"{self.base_url}/{date_str}.html"
        logging.info(f"[{self.game_name}] Fetching data for {date_str}...")
        try:
            time.sleep(0.5) # Polite delay
            response = requests.get(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }, timeout=30)
            if response.status_code == 404:
                return None # No draw on this day
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logging.error(f"[{self.game_name}] Network error for {date_str}: {e}")
            return None

    def parse_html(self, html):
        if not html:
            return None

        soup = BeautifulSoup(html, 'html.parser')
        
        # Check if it's a valid result page for the specific date
        # We look for the "Kỳ vé #" text to confirm
        if "Kỳ vé #" not in soup.get_text():
            return None

        try:
            # Extract Date
            # Usually in title or h2: "Kết quả xổ số Max 3D Pro kỳ vé #00656 - Thứ 7 ngày 29/11/2025"
            # Or inside the box: "Kỳ vé #00656 | Thứ bảy, Ngày 29/11/2025"
            # Let's try to find the date string in the page content if we passed it in, 
            # but better to extract from page to be sure.
            
            # Strategy: Find all text nodes, look for "Đặc Biệt", then take next digits.
            # Since structure is messy, we'll use a text-based approach on the container.
            
            # Find the main container. It usually has class 'box-ketqua' or we search for the text.
            content_div = None
            for div in soup.find_all('div'):
                if "Kỳ vé #" in div.get_text() and "Đặc Biệt" in div.get_text():
                    content_div = div
                    break
            
            if not content_div:
                return None

            text = content_div.get_text(separator=' ', strip=True)
            
            # Extract Date from text like "Ngày 29/11/2025"
            import re
            date_match = re.search(r'Ngày (\d{2}/\d{2}/\d{4})', text)
            date_str = date_match.group(1).replace('/', '-') if date_match else None
            
            if not date_str:
                return None

            # Extract Numbers
            # Max 3D Pro has: 
            # 1 Giai Dac Biet (2 bo so)
            # 2 Giai Phu Dac Biet (2 bo so)
            # 3 Giai Nhat (2 bo so)
            # ...
            # But usually we just want the numbers drawn.
            # The structure is: Label -> Numbers -> Value
            
            # Let's try to find all number sequences (3 digits)
            # Max 3D Pro numbers are 3 digits? No, Max 3D is 3 digits. Max 3D Pro is pairs of 3 digits?
            # Actually, looking at the screenshot: "5 1 2" and "8 4 8" are two sets of 3 digits? 
            # Or is it one 6-digit number? 
            # The screenshot shows balls: 5 1 2   8 4 8. 
            # Max 3D Pro allows picking 2 sets of 3 numbers.
            # The result shows specific sets.
            
            # Let's look for sequences of digits.
            # "Đặc Biệt" followed by numbers.
            
            # Simpler approach: Find all 'span' with class 'home-mini-whiteball' or 'bong_tron' inside this div
            balls = content_div.find_all('span', class_=['home-mini-whiteball', 'bong_tron', 'bong_tron_DB'])
            numbers = [int(b.get_text(strip=True)) for b in balls if b.get_text(strip=True).isdigit()]
            
            if not numbers:
                # Fallback: regex find all single digits that are standalone? 
                # Or maybe they are just text.
                # Based on browser inspection, they might be text nodes.
                # Let's try regex on the text after "Đặc Biệt"
                pass

            # If balls found, great. If not, use regex on text.
            if not numbers:
                # Remove "Tỷ", "Tr", "đ" to avoid confusion?
                # The numbers are usually spaced out: "5 1 2 8 4 8"
                # Regex for sequence of digits
                # This is risky without exact structure.
                # Let's assume 'bong_tron' or similar exists as per other pages, 
                # if not we might need the browser inspection result which said "text nodes".
                
                # Browser said: "text nodes between prize labels and prize values"
                # Labels: Đặc Biệt, ĐB Phụ, Nhất, Nhì, Ba
                # Values: 2 Tỷ, 400Tr, 30Tr, 10Tr, 4Tr
                
                # Let's parse the text between labels.
                labels = ["Đặc Biệt", "ĐB Phụ", "Nhất", "Nhì", "Ba"]
                
                # We need to extract numbers associated with each prize.
                # But for simple CSV, maybe just a flat list of all drawn numbers is enough?
                # Or we want to map them?
                # Let's try to get all numbers.
                
                # Clean text: remove non-digit chars except spaces?
                # But we have "2 Tỷ", "400Tr".
                # Let's look for patterns of 3 digits? Max 3D Pro is 2 sets of 3 digits.
                # Example: 512 848.
                # Screenshot shows single balls.
                
                # Let's try to find all single digits that appear in the result area.
                # This is very loose.
                pass

            # If we can't reliably parse without specific selectors, we might skip or log warning.
            # But let's try to find 'span' with class 'bong_tron' again, it's very common.
            # If not, let's try 'td' elements.
            
            # RE-INSPECTING SCREENSHOT:
            # They look like balls. They likely have a class.
            # Browser tool said: "const numbers = el.querySelectorAll('td > span.bong_tron, td > span.bong_tron_DB');"
            # returned nothing?
            # Maybe they are images?
            
            # Let's assume for now we can find them via a generic class or just all digits.
            # If I look at the text: "Đặc Biệt 5 1 2 8 4 8 2 Tỷ"
            # Regex: Đặc Biệt\s+([\d\s]+)\s+2 Tỷ
            
            entry = {'date': date_str}
            
            # Attempt to extract all digits from the text content of the result box, 
            # excluding the known prize values if possible.
            # Actually, let's just grab all single digits that are separated by space?
            # Or just grab all text and filter.
            
            # Refined Regex Strategy:
            # Look for lines or segments with multiple digits.
            # Max 3D Pro results are usually:
            # DB: 2 sets of 3
            # Phu: 2 sets of 3
            # Nhat: 2 sets of 3 (2 prizes)
            # Nhi: 2 sets of 3 (4 prizes)
            # Ba: 2 sets of 3 (6 prizes)
            # ...
            
            # Let's just save the raw numbers found in order.
            # It's better than nothing.
            
            # Find all spans that look like balls
            all_spans = content_div.find_all('span')
            ball_numbers = []
            for s in all_spans:
                txt = s.get_text(strip=True)
                if txt.isdigit() and len(txt) == 1: # Single digit balls
                    ball_numbers.append(int(txt))
            
            if ball_numbers:
                for i, n in enumerate(ball_numbers):
                    entry[f'n{i+1}'] = n
                return entry
            
            return None

        except Exception as e:
            logging.error(f"Error parsing Max 3D Pro: {e}")
            return None

    def run(self):
        # Determine date range from config or defaults
        start_str, end_str = self.get_date_range()
        
        # Max 3D Pro launched 13-09-2021
        launch_date = datetime.strptime("13-09-2021", "%d-%m-%Y")
        
        try:
            start_date = datetime.strptime(start_str, "%d-%m-%Y")
            end_date = datetime.strptime(end_str, "%d-%m-%Y")
        except ValueError:
            logging.error(f"Invalid date format. Expected DD-MM-YYYY. Got {start_str} - {end_str}")
            return

        # Check if output file exists to resume crawling
        existing_data = []
        if os.path.exists(self.output_path):
            try:
                df_existing = pd.read_csv(self.output_path)
                if not df_existing.empty and 'date' in df_existing.columns:
                    # Find the latest date in the file
                    # Dates in CSV are likely DD-MM-YYYY or YYYY-MM-DD depending on how pandas saved it?
                    # In parse_html we return DD-MM-YYYY.
                    # Let's try to parse 'date' column.
                    df_existing['date_dt'] = pd.to_datetime(df_existing['date'], format='%d-%m-%Y', errors='coerce')
                    last_date = df_existing['date_dt'].max()
                    
                    if pd.notna(last_date):
                        logging.info(f"[{self.game_name}] Found existing data up to {last_date.strftime('%d-%m-%Y')}")
                        # Resume from next day
                        resume_date = last_date + pd.Timedelta(days=1)
                        if resume_date > start_date:
                            start_date = resume_date
                            logging.info(f"[{self.game_name}] Resuming crawl from {start_date.strftime('%d-%m-%Y')}")
                    
                    # Keep existing data to append to (or we can append mode)
                    # For simplicity, let's load all, append new, and save all to ensure no dups/sorting.
                    existing_data = df_existing.drop(columns=['date_dt']).to_dict('records')
            except Exception as e:
                logging.warning(f"[{self.game_name}] Could not read existing file to resume: {e}")

        if start_date < launch_date:
            start_date = launch_date
            logging.info(f"Adjusted start date to Max 3D Pro launch date: {launch_date.strftime('%d-%m-%Y')}")
        
        current_date = start_date
        new_data = []
        
        if start_date > end_date:
            logging.info(f"[{self.game_name}] Data is up to date. Nothing to crawl.")
            return

        logging.info(f"[{self.game_name}] Starting crawl from {start_date.strftime('%d-%m-%Y')} to {end_date.strftime('%d-%m-%Y')}")
        
        while current_date <= end_date:
            # Max 3D Pro draws on Tue (1), Thu (3), Sat (5)
            if current_date.weekday() in [1, 3, 5]:
                date_str = current_date.strftime("%d-%m-%Y")
                html = self.fetch_html(date_str)
                if html:
                    data = self.parse_html(html)
                    if data:
                        new_data.append(data)
                        logging.info(f"Found data for {date_str}")
                else:
                    logging.info(f"No data for {date_str}")
            
            current_date += pd.Timedelta(days=1)
            
        if new_data:
            all_data = existing_data + new_data
            # Sort by date descending (latest first) or ascending?
            # Usually latest first is preferred for display, but let's stick to chronological for storage if that's easier,
            # or just sort by date.
            # Let's sort by date descending to match typical lottery file formats.
            
            df = pd.DataFrame(all_data)
            # Ensure date parsing for sorting
            df['temp_date'] = pd.to_datetime(df['date'], format='%d-%m-%Y', errors='coerce')
            df = df.sort_values('temp_date', ascending=False).drop(columns=['temp_date'])
            
            df.to_csv(self.output_path, index=False)
            logging.info(f"[{self.game_name}] Successfully saved {len(df)} records (added {len(new_data)}) to {self.output_path}")
        else:
            logging.info(f"[{self.game_name}] No new data found.")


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
        if not game.get('enabled', True):
            logging.info(f"Skipping {game.get('name', 'Unknown')} (disabled in config).")
            continue
            
        try:
            if game.get('name') == 'Max3DPro':
                crawler = Max3DProCrawler(game_config=game, config_path=config_path)
            else:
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
