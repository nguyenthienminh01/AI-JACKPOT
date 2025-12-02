import sys
import os
import yaml
import logging
import pandas as pd
from collections import Counter
from datetime import datetime

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.llm_agent import LLMAgent

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Orchestrator")

RESULTS_DIR = "results/agents"

def load_config():
    try:
        with open("config.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}

def ensure_results_dir():
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

def run_agents():
    config = load_config()
    agents_conf = config.get('agents', [])
    strategies = config.get('strategies', ["MonteCarlo", "Frequency", "RAG"])
    lottery_games = config.get('lottery_games', [])
    
    if not agents_conf:
        logger.warning("No agents configured.")
        return
    
    if not lottery_games:
        logger.warning("No lottery games configured.")
        return

    ensure_results_dir()
    
    all_ensemble_numbers = []

    print("\n" + "="*60)
    print("      MULTI-STRATEGY AI PREDICTION ENGINE")
    print("="*60 + "\n")
    logger.info(f"Python Executable: {sys.executable}")
    logger.info(f"Predicting for {len(lottery_games)} lottery game(s)")

    for agent_cfg in agents_conf:
        if not agent_cfg.get('enabled', True):
            continue
            
        agent_name = agent_cfg.get('name', 'Unknown_Agent')
        logger.info(f"Starting Agent: {agent_name}...")
        
        agent_results = []
        
        # Loop through each lottery game
        for game in lottery_games:
            if not game.get('enabled', True):
                continue
                
            game_name = game.get('name', 'Unknown')
            logger.info(f"  [{game_name}] Initializing predictions...")
            
            # Initialize Agent with game config
            agent = LLMAgent(agent_name, config, agent_cfg, game_config=game)
            
            # Run Strategies for this game
            for strategy in strategies:
                logger.info(f"    [{game_name}] Executing Strategy: {strategy}")
                predictions = agent.predict(strategy, rounds=1)
                
                for p in predictions:
                    p['lottery_game'] = game_name  # Add game identifier
                    p['strategy'] = strategy
                    p['prediction_date'] = datetime.now().strftime("%d-%m-%Y") # Add date for verification
                    agent_results.append(p)
                    all_ensemble_numbers.extend(p['numbers'])
                    print(f"      [{game_name}/{strategy}] {p['numbers']} | {p['reasoning'][:40]}...")

        # Save Agent Results (all games combined)
        if agent_results:
            # Save as JSON for frontend
            # Save as JSON for frontend
            import json
            output_path = os.path.join(RESULTS_DIR, f"{agent_name}.json")
            
            existing_data = []
            if os.path.exists(output_path):
                try:
                    with open(output_path, 'r', encoding='utf-8') as f:
                        existing_data = json.load(f)
                        if not isinstance(existing_data, list):
                            logger.warning(f"Existing data in {output_path} is not a list. Resetting.")
                            existing_data = []
                except Exception as e:
                    logger.warning(f"Error reading existing data from {output_path}: {e}. Resetting.")
                    existing_data = []
            
            # Append new results
            existing_data.extend(agent_results)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(agent_results)} new predictions for {agent_name} to {output_path} (Total: {len(existing_data)})")
            
            # Optional: Keep CSV for debugging if needed, or remove. 
            # User specifically asked for JSON for frontend.
            # Let's keep CSV commented out or just replace it. I'll replace it to keep it clean.

    # Final Ensemble
    print("\n" + "="*60)
    print("      FINAL ENSEMBLE CONSENSUS")
    print("="*60)
    
    if not all_ensemble_numbers:
        print("No predictions generated.")
        return

    counter = Counter(all_ensemble_numbers)
    consensus_numbers = [num for num, count in counter.most_common(6)]
    consensus_numbers.sort()
    
    print(f"\nTop Consensus Numbers: {consensus_numbers}")
    print("\nDetailed Frequency (Top 10):")
    for num, count in counter.most_common(10):
        print(f"Number {num}: chosen {count} times")
        
    print("\n" + "="*60)

if __name__ == "__main__":
    run_agents()
