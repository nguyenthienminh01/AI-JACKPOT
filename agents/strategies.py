import random
import os
import collections
from typing import List, Dict, Any
from .base_agent import BaseAgent

class MonteCarloAgent(BaseAgent):
    """
    Agent that uses Monte Carlo simulation (random sampling) to predict numbers.
    """
    def predict(self, rounds: int = 5) -> List[Dict[str, Any]]:
        predictions = []
        for i in range(rounds):
            # Simulation: Draw 6 numbers from 1-55
            numbers = sorted(random.sample(range(1, 56), 6))
            predictions.append({
                "round": i + 1,
                "numbers": numbers,
                "reasoning": "Monte Carlo Simulation: Random sampling based on uniform distribution assumption."
            })
        return predictions

class FrequencyAgent(BaseAgent):
    """
    Agent that uses Frequency Analysis (Hot/Cold numbers) from historical data.
    """
    def predict(self, rounds: int = 5) -> List[Dict[str, Any]]:
        if self.history.empty:
            return MonteCarloAgent(self.name, self.config).predict(rounds)

        # Calculate frequency of all main numbers (n1 to n6)
        all_numbers = []
        for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
            if col in self.history.columns:
                all_numbers.extend(self.history[col].tolist())
        
        counter = collections.Counter(all_numbers)
        most_common = [num for num, count in counter.most_common(55)] # Sorted by frequency
        
        predictions = []
        for i in range(rounds):
            # Strategy: Mix of Hot (top 20) and Cold (bottom 20)
            # This adds some randomness to the "Hot" strategy so it's not static
            
            hot_pool = most_common[:20]
            cold_pool = most_common[-20:]
            
            # Pick 4 hot, 2 cold
            try:
                nums = random.sample(hot_pool, 4) + random.sample(cold_pool, 2)
            except ValueError:
                # Fallback if pools are too small
                nums = random.sample(range(1, 56), 6)
                
            predictions.append({
                "round": i + 1,
                "numbers": sorted(nums),
                "reasoning": f"Frequency Analysis: Selected 4 hot numbers (high freq) and 2 cold numbers (low freq) from history."
            })
        return predictions

class RAGAgent(BaseAgent):
    """
    Agent that uses RAG (Vector DB) to find strategies and simulate LLM prediction.
    """
    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)
        self.predictor = None
        self._init_predictor()

    def _init_predictor(self):
        # Lazy load the RAG predictor from the root directory script
        # In a real app, this logic should be in a shared module, but we reuse rag_predict.py logic
        try:
            import sys
            sys.path.append(os.getcwd()) # Ensure root is in path
            from rag_predict import LotteryPredictor
            self.predictor = LotteryPredictor()
        except ImportError:
            self.logger.warning("Could not import LotteryPredictor. RAG features disabled.")

    def predict(self, rounds: int = 5) -> List[Dict[str, Any]]:
        predictions = []
        for i in range(rounds):
            if self.predictor:
                # Use the existing logic from rag_predict.py
                # It currently generates 1 prediction. We call it multiple times.
                result = self.predictor.generate_prediction()
                predictions.append({
                    "round": i + 1,
                    "numbers": result['numbers'],
                    "reasoning": f"RAG Analysis: {result['reasoning']}"
                })
            else:
                # Fallback
                numbers = sorted(random.sample(range(1, 56), 6))
                predictions.append({
                    "round": i + 1,
                    "numbers": numbers,
                    "reasoning": "RAG Fallback: Simulation due to missing dependencies."
                })
        return predictions

class GroqAgent(BaseAgent):
    """
    Agent that uses Groq API (via OpenAI client) to generate predictions.
    """
    def predict(self, rounds: int = 5) -> List[Dict[str, Any]]:
        api_key = self.config.get('openai_api_key') or self.config.get('agents', [])[-1].get('openai_api_key')
        base_url = self.config.get('openai_base_url') or "https://api.groq.com/openai/v1"
        model = self.config.get('basemodel') or "llama-3.1-8b-instant"

        # Find specific config for this agent if self.config is global
        if 'agents' in self.config:
            for agent_cfg in self.config['agents']:
                if agent_cfg.get('name') == self.name:
                    api_key = agent_cfg.get('openai_api_key', api_key)
                    base_url = agent_cfg.get('openai_base_url', base_url)
                    model = agent_cfg.get('basemodel', model)
                    break

        if not api_key:
            return MonteCarloAgent(self.name, self.config).predict(rounds)

        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url=base_url)
            
            recent_history = self.get_recent_draws(limit=10)
            prompt = f"""
            You are an expert lottery predictor for Vietlott Power 6/55.
            The numbers range from 01 to 55.
            Here are the last 10 draw results:
            {recent_history}
            
            Analyze the patterns and predict 6 unique numbers for the next draw.
            Output ONLY the 6 numbers separated by commas, followed by a brief reasoning.
            Format: "n1, n2, n3, n4, n5, n6 | Reasoning"
            """

            predictions = []
            for i in range(rounds):
                try:
                    response = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.7
                    )
                    content = response.choices[0].message.content.strip()
                    
                    # Parse output
                    if "|" in content:
                        nums_str, reasoning = content.split("|", 1)
                    else:
                        nums_str = content
                        reasoning = "AI Prediction"
                    
                    # Extract numbers
                    import re
                    nums = [int(n) for n in re.findall(r'\d+', nums_str)]
                    nums = [n for n in nums if 1 <= n <= 55]
                    nums = list(set(nums)) # Unique
                    
                    # Fill if missing
                    while len(nums) < 6:
                        new_n = random.randint(1, 55)
                        if new_n not in nums:
                            nums.append(new_n)
                    
                    predictions.append({
                        "round": i + 1,
                        "numbers": sorted(nums[:6]),
                        "reasoning": reasoning.strip()
                    })
                except Exception as e:
                    self.logger.error(f"Groq API Error: {e}")
                    # Fallback
                    predictions.append(MonteCarloAgent(self.name, self.config).predict(1)[0])
            
            return predictions

        except ImportError:
            self.logger.error("OpenAI library not installed. Cannot use GroqAgent.")
            return MonteCarloAgent(self.name, self.config).predict(rounds)
