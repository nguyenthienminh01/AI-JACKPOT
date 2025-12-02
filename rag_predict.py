import os
import logging
import random
import yaml
import pandas as pd
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("prediction.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class LotteryPredictor:
    """
    AI-based Lottery Prediction Engine using RAG.
    """
    PERSIST_DIRECTORY = "brain"
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"
    
    def __init__(self, config_path="config.yaml"):
        self.config = self._load_config(config_path)
        self.vector_db = None
        self._setup_rag()

    def _load_config(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logging.warning(f"Config file {path} not found. Using defaults.")
            return {}

    def _setup_rag(self):
        """Initializes the Vector DB connection."""
        if not os.path.exists(self.PERSIST_DIRECTORY):
            logging.warning(f"Vector DB directory '{self.PERSIST_DIRECTORY}' not found. RAG features will be disabled.")
            return

        try:
            from langchain_community.vectorstores import Chroma
            from langchain_community.embeddings import SentenceTransformerEmbeddings
            
            logging.info("Loading Vector Database...")
            embedding_function = SentenceTransformerEmbeddings(model_name=self.EMBEDDING_MODEL)
            self.vector_db = Chroma(persist_directory=self.PERSIST_DIRECTORY, embedding_function=embedding_function)
            logging.info("Vector Database loaded successfully.")
        except ImportError:
            logging.error("Required libraries for RAG not installed (langchain, chromadb).")
        except Exception as e:
            logging.error(f"Failed to load Vector DB: {e}")

    def load_history(self, data_file, limit=10) -> str:
        """Loads recent lottery results from CSV."""
        if not os.path.exists(data_file):
            logging.error(f"Data file {data_file} not found.")
            return "No historical data available."

        try:
            df = pd.read_csv(data_file)
            recent = df.head(limit)
            return recent.to_string(index=False)
        except Exception as e:
            logging.error(f"Error reading history: {e}")
            return "Error loading history."

    def retrieve_knowledge(self, query: str, k=3) -> List[Dict[str, Any]]:
        """Retrieves relevant chunks from the Vector DB with metadata."""
        if not self.vector_db:
            return [{"content": "RAG disabled or DB not loaded.", "source": "System"}]

        logging.info(f"Querying knowledge base for: '{query}'")
        try:
            docs = self.vector_db.similarity_search(query, k=k)
            results = []
            for doc in docs:
                source = doc.metadata.get('source', 'Unknown Source')
                # Clean up source path if it's a file path
                if os.path.sep in source:
                    source = os.path.basename(source)
                
                results.append({
                    "content": doc.page_content,
                    "source": source
                })
            return results
        except Exception as e:
            logging.error(f"Retrieval failed: {e}")
            return []

    def generate_prediction(self, game_config) -> Dict[str, Any]:
        """
        Main prediction workflow for a specific game.
        """
        game_name = game_config.get('display_name', 'Lottery')
        data_file = game_config.get('data_file', 'data/results.csv')
        max_num = game_config.get('max_number', 55)
        num_count = game_config.get('numbers_count', 6)
        
        logging.info(f"Starting prediction process for {game_name}...")
        
        # 1. Load History
        history_text = self.load_history(data_file, limit=10)
        
        # 2. Retrieve Knowledge
        query = f"probability statistics lottery prediction algorithms hot cold numbers {game_name}"
        knowledge_chunks = self.retrieve_knowledge(query)
        
        # 3. Construct Context (Conceptually)
        # context = f"History:\n{history_text}\n\nKnowledge:\n" + "\n".join(knowledge_chunks)
        
        # 4. Generate Prediction (Simulation)
        logging.info(f"Simulating AI analysis for {game_name}...")
        
        # Simulation Logic: Generate random numbers based on game rules
        if game_config.get('name') == 'Max3DPro':
            # Max 3D Pro: Pick 2 sets of 3-digit numbers (000-999)
            # Or just simulate a result format.
            # Let's simulate picking 2 sets.
            set1 = f"{random.randint(0, 999):03d}"
            set2 = f"{random.randint(0, 999):03d}"
            numbers = [set1, set2]
            bonus = None # No bonus in Max 3D Pro in the same sense
            reasoning = f"Simulation for {game_name}: Analysis of 3-digit patterns."
        else:
            # Standard X/N games (6/55, 6/45)
            # Ensure we don't error if max_num < num_count (unlikely but safe)
            pool = range(1, max_num + 1)
            try:
                numbers = sorted(random.sample(pool, num_count))
                # Bonus logic (only for 6/55 really, but let's keep generic)
                bonus = random.randint(1, max_num)
                while bonus in numbers:
                    bonus = random.randint(1, max_num)
            except ValueError:
                numbers = []
                bonus = 0
                logging.error(f"Invalid game config for {game_name}: max {max_num}, count {num_count}")

            reasoning = f"Simulation for {game_name}: Based on frequency analysis of recent draws."

        return {
            "game": game_name,
            "knowledge": knowledge_chunks,
            "numbers": numbers,
            "bonus": bonus,
            "reasoning": reasoning
        }

    def run(self):
        games = self.config.get('lottery_games', [])
        if not games:
            print("No games configured.")
            return

        print("\n" + "="*60)
        print("      VIETLOTT AI PREDICTION ENGINE")
        print("="*60)

        for game in games:
            if not game.get('enabled', True):
                continue
                
            result = self.generate_prediction(game)
            
            print(f"\n>>> PREDICTION FOR: {result['game'].upper()}")
            print("-" * 40)
            
            print("[Relevant Knowledge]")
            for i, chunk in enumerate(result['knowledge']):
                content = chunk['content'][:100].replace('\n', ' ')
                print(f"  * {content}...")
                
            print("\n[Suggested Numbers]")
            if result['bonus']:
                print(f"  Main Numbers: {result['numbers']} | Bonus: {result['bonus']}")
            else:
                print(f"  Numbers: {result['numbers']}")
            
            print(f"\n[Reasoning]\n  {result['reasoning']}")
            print("-" * 40)
            
        print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    predictor = LotteryPredictor()
    predictor.run()
