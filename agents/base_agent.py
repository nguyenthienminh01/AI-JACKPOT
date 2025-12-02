import pandas as pd
import logging
import os
import yaml
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseAgent(ABC):
    """
    Abstract Base Class for all Lottery Prediction Agents.
    """
    
    def __init__(self, name: str, config: Dict[str, Any], game_config: Dict[str, Any] = None):
        """
        Initialize base agent.
        
        Args:
            name: Agent name
            config: Global configuration
            game_config: Lottery game configuration (name, max_number, data_file etc.)
        """
        self.name = name
        self.config = config
        self.game_config = game_config or {}
        self.game_name = game_config.get('name', 'Power655') if game_config else 'Power655'
        self.max_number = game_config.get('max_number', 55) if game_config else 55
        self.data_file = game_config.get('data_file', 'data/power655_results.csv') if game_config else 'data/power655_results.csv'
        
        self.logger = self._setup_logger()
        self.history = self._load_history()
    
    def _setup_logger(self):
        logger = logging.getLogger(self.name)
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def _load_history(self) -> pd.DataFrame:
        if not os.path.exists(self.data_file):
            self.logger.warning(f"Data file {self.data_file} not found.")
            return pd.DataFrame()
        try:
            df = pd.read_csv(self.data_file)
            self.logger.info(f"Loaded {len(df)} historical records for {self.game_name}")
            return df
        except Exception as e:
            self.logger.error(f"Error loading history: {e}")
            return pd.DataFrame()
    
    @abstractmethod
    def predict(self, rounds: int = 5) -> List[Dict[str, Any]]:
        """
        Generates predictions.
        Returns a list of dictionaries, each containing:
        - 'numbers': List[int] (6 numbers)
        - 'reasoning': str
        """
        pass
    
    def get_recent_draws(self, limit: int = 10) -> str:
        """Returns a formatted string of recent draw results for use in prompts"""
        if self.history.empty:
            return f"No historical data available for {self.game_name}."
        
        recent = self.history.head(limit)
        return f"Recent {self.game_name} draws:\n" + recent.to_string(index=False)
