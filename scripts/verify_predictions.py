import os
import json
import yaml
import pandas as pd
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Verifier")

RESULTS_DIR = "results/agents"
DATA_DIR = "data"

def load_config():
    try:
        with open("config.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}

def load_game_data(game_name, config):
    """Loads the CSV data for a specific game."""
    # Find game config
    games = config.get('lottery_games', [])
    game_conf = next((g for g in games if g.get('name') == game_name), None)
    
    if not game_conf:
        # Try to guess filename if config not found
        filename = f"{game_name.lower().replace(' ', '')}_results.csv"
    else:
        filename = os.path.basename(game_conf.get('data_file', 'results.csv'))
        
    path = os.path.join(DATA_DIR, filename)
    
    if not os.path.exists(path):
        logger.warning(f"Data file for {game_name} not found at {path}")
        return None
        
    try:
        df = pd.read_csv(path)
        # Ensure date column is datetime
        # Handle mixed formats (slashes or dashes)
        df['date_obj'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
        return df
    except Exception as e:
        logger.error(f"Error loading data for {game_name}: {e}")
        return None

def check_matches(prediction_nums, result_nums):
    """Calculates how many numbers match."""
    set_pred = set(prediction_nums)
    set_res = set(result_nums)
    matches = set_pred.intersection(set_res)
    # Convert to standard int for clean printing
    return len(matches), sorted([int(x) for x in list(matches)])

def verify_predictions():
    config = load_config()
    
    if not os.path.exists(RESULTS_DIR):
        logger.warning(f"No results directory found at {RESULTS_DIR}")
        return

    agent_files = [f for f in os.listdir(RESULTS_DIR) if f.endswith('.json')]
    
    if not agent_files:
        logger.info("No agent predictions found to verify.")
        return

    print("\n" + "="*60)
    print("      PREDICTION VERIFICATION REPORT")
    print("="*60)

    stats = {}

    for filename in agent_files:
        agent_name = filename.replace('.json', '')
        filepath = os.path.join(RESULTS_DIR, filename)
        
        stats[agent_name] = {'total': 0, 'wins': 0}
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                predictions = json.load(f)
        except Exception as e:
            logger.error(f"Error reading {filename}: {e}")
            continue
            
        print(f"\nAgent: {agent_name}")
        print("-" * 40)
        
        for pred in predictions:
            game_name = pred.get('lottery_game', 'Unknown')
            pred_date_str = pred.get('prediction_date')
            numbers = pred.get('numbers', [])
            strategy = pred.get('strategy', 'Unknown')
            
            if not pred_date_str:
                # Skip if no date (old predictions)
                continue
                
            try:
                pred_date = datetime.strptime(pred_date_str, "%d-%m-%Y")
            except ValueError:
                logger.warning(f"Invalid date format in prediction: {pred_date_str}")
                continue
                
            # Load game data
            df = load_game_data(game_name, config)
            if df is None:
                continue
                
            # Find the first draw >= prediction date
            # Sort by date ascending
            df = df.sort_values('date_obj')
            future_draws = df[df['date_obj'] >= pred_date]
            
            if future_draws.empty:
                print(f"  [{game_name}] {strategy} ({pred_date_str}): Waiting for draw...")
                continue
                
            # Get the nearest draw
            draw = future_draws.iloc[0]
            draw_date_str = draw['date']
            
            # Extract result numbers
            # Assuming columns are n1, n2, ... n6
            result_nums = []
            for i in range(1, 7):
                col = f'n{i}'
                if col in draw:
                    result_nums.append(int(draw[col]))
            
            match_count, matched_nums = check_matches(numbers, result_nums)
            
            # Determine status
            status = "LOSS"
            if match_count >= 3:
                status = "WIN (Small)"
            if match_count >= 4:
                status = "WIN (Medium)"
            if match_count >= 5:
                status = "WIN (Big)"
            if match_count == 6:
                status = "JACKPOT"
            
            # Update stats
            stats[agent_name]['total'] += 1
            if match_count >= 3:
                stats[agent_name]['wins'] += 1
                
            print(f"  [{game_name}] {strategy} - Predicted: {pred_date_str} | Draw: {draw_date_str}")
            print(f"    Nums: {numbers} -> Result: {result_nums}")
            print(f"    Matches: {match_count} {matched_nums} -> {status}")

    print("\n" + "="*60)
    print("      PERFORMANCE SUMMARY")
    print("="*60)
    print(f"{'Agent':<20} | {'Total':<8} | {'Wins':<8} | {'Win Rate':<10}")
    print("-" * 56)
    
    for agent, data in stats.items():
        total = data['total']
        wins = data['wins']
        rate = (wins / total * 100) if total > 0 else 0.0
        print(f"{agent:<20} | {total:<8} | {wins:<8} | {rate:.2f}%")

    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    verify_predictions()
