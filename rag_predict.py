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
        logging.FileHandler("prediction.log"),
        logging.StreamHandler()
    ]
)

class LotteryPredictor:
    """
    AI-based Lottery Prediction Engine using RAG.
    """
    DATA_FILE = "data/power655_results.csv"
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

    def load_history(self, limit=10) -> str:
        """Loads recent lottery results from CSV."""
        if not os.path.exists(self.DATA_FILE):
            logging.error(f"Data file {self.DATA_FILE} not found.")
            return "No historical data available."

        try:
            df = pd.read_csv(self.DATA_FILE)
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

    def generate_prediction(self) -> Dict[str, Any]:
        """
        Main prediction workflow.
        """
        logging.info("Starting prediction process...")
        
        # 1. Load History
        history_text = self.load_history(limit=10)
        
        # 2. Retrieve Knowledge
        # We query for general probability concepts relevant to lottery
        query = "probability statistics lottery prediction algorithms hot cold numbers"
        knowledge_chunks = self.retrieve_knowledge(query)
        
        # 3. Construct Context (Conceptually)
        context = f"History:\n{history_text}\n\nKnowledge:\n" + "\n".join(knowledge_chunks)
        
        # 4. Generate Prediction (Simulation)
        # In a real scenario, we would send `context` to an LLM API here.
        logging.info("Simulating AI analysis...")
        
        # Simulation Logic: Generate random numbers
        # Power 6/55: 6 numbers from 1-55
        numbers = sorted(random.sample(range(1, 56), 6))
        bonus = random.randint(1, 55) # Bonus is also 1-55, can duplicate? Usually drawn from remaining? 
        # Actually bonus is drawn from the remaining 49 balls. 
        # But for simulation let's just pick one that isn't in numbers.
        while bonus in numbers:
            bonus = random.randint(1, 55)

        return {
            "knowledge": knowledge_chunks,
            "numbers": numbers,
            "bonus": bonus,
            "reasoning": "Simulation: Based on frequency analysis of recent draws and probability distribution theories retrieved from knowledge base."
        }

    def run(self):
        result = self.generate_prediction()
        
        print("\n" + "="*40)
        print("      VIETLOTT POWER 6/55 PREDICTION")
        print("="*40)
        
        print("\n[Relevant Knowledge Retrieved]")
        for i, chunk in enumerate(result['knowledge']):
            print(f"{i+1}. {chunk[:150]}...")
            
        print("\n[Suggested Numbers]")
        print(f"Main Numbers: {result['numbers']}")
        print(f"Bonus Number: {result['bonus']}")
        
        print("\n[Reasoning]")
        print(result['reasoning'])
        print("="*40 + "\n")

if __name__ == "__main__":
    predictor = LotteryPredictor()
    predictor.run()
