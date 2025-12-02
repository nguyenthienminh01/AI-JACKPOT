import os
import glob
import logging
import shutil
from typing import List, Optional
from tqdm import tqdm

from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_core.documents import Document

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("ingestion.log"),
        logging.StreamHandler()
    ]
)

class KnowledgeBrain:
    """
    Manages the ingestion of documents into a vector database (Brain).
    """
    KNOWLEDGE_DIR = "knowledge"
    PERSIST_DIRECTORY = "brain"
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"

    def __init__(self):
        self.embedding_function = SentenceTransformerEmbeddings(model_name=self.EMBEDDING_MODEL)
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure necessary directories exist."""
        if not os.path.exists(self.KNOWLEDGE_DIR):
            os.makedirs(self.KNOWLEDGE_DIR)
            logging.info(f"Created {self.KNOWLEDGE_DIR} directory.")
        
        # We don't create PERSIST_DIRECTORY here, Chroma will handle it.

    def load_documents(self) -> List[Document]:
        """
        Loads documents from the knowledge directory.
        Supports PDF, TXT, and DOCX.
        """
        documents = []
        
        # Define loaders for supported extensions
        loaders = {
            "*.pdf": PyPDFLoader,
            "*.txt": lambda path: TextLoader(path, encoding="utf-8"),
            "*.docx": Docx2txtLoader
        }

        logging.info("Starting document loading...")
        
        files_to_process = []
        for pattern in loaders.keys():
            files_to_process.extend(glob.glob(os.path.join(self.KNOWLEDGE_DIR, pattern)))

        if not files_to_process:
            logging.warning("No files found in knowledge directory.")
            return []

        for file_path in tqdm(files_to_process, desc="Loading Documents", ascii=True, ncols=75):
            try:
                ext = os.path.splitext(file_path)[1].lower()
                # Find matching loader
                loader_cls = None
                if ext == '.pdf': loader_cls = loaders["*.pdf"]
                elif ext == '.txt': loader_cls = loaders["*.txt"]
                elif ext == '.docx': loader_cls = loaders["*.docx"]
                
                if loader_cls:
                    # logging.info(f"Loading file: {file_path}") # Commented out to keep progress bar clean
                    loader = loader_cls(file_path)
                    docs = loader.load()
                    documents.extend(docs)
            except Exception as e:
                logging.error(f"Failed to load {file_path}: {e}")

        logging.info(f"Total documents loaded: {len(documents)}")
        return documents

    def chunk_text(self, documents: List[Document]) -> List[Document]:
        """
        Splits documents into smaller chunks for embedding.
        """
        if not documents:
            return []
            
        logging.info("Chunking documents...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.CHUNK_SIZE, 
            chunk_overlap=self.CHUNK_OVERLAP
        )
        chunks = text_splitter.split_documents(documents)
        logging.info(f"Created {len(chunks)} text chunks.")
        return chunks

    def generate_embeddings(self, chunks: List[Document]):
        """
        Generates embeddings and stores them in the vector database.
        Handles deduplication by resetting the collection.
        """
        if not chunks:
            logging.warning("No chunks to process.")
            return

        logging.info(f"Generating embeddings and storing in '{self.PERSIST_DIRECTORY}'...")
        
        if os.path.exists(self.PERSIST_DIRECTORY):
            logging.info("Clearing existing brain to prevent duplicates...")
            try:
                shutil.rmtree(self.PERSIST_DIRECTORY)
            except Exception as e:
                logging.error(f"Error clearing brain directory: {e}")

        try:
            # Create new vector store
            # Chroma.from_documents doesn't support a progress bar natively easily without batching manually.
            # But we can print a message. For better UX, let's batch it manually if we really want a bar,
            # but for now, let's just use a simple spinner or message, or batch it.
            # Let's batch it to show progress.
            
            batch_size = 100
            db = Chroma(persist_directory=self.PERSIST_DIRECTORY, embedding_function=self.embedding_function)
            
            total_chunks = len(chunks)
            for i in tqdm(range(0, total_chunks, batch_size), desc="Embedding Chunks", ascii=True, ncols=75):
                batch = chunks[i:i + batch_size]
                db.add_documents(batch)
                
            db.persist()
            logging.info("Vector database successfully updated.")
        except Exception as e:
            logging.error(f"Failed to create vector store: {e}")

    def save_vectors(self):
        """
        Orchestrates the ingestion process.
        """
        docs = self.load_documents()
        if not docs:
            logging.warning("No documents found to ingest. Please add files to 'knowledge/'.")
            return
            
        chunks = self.chunk_text(docs)
        self.generate_embeddings(chunks)
        logging.info("Ingestion process completed successfully.")

if __name__ == "__main__":
    brain = KnowledgeBrain()
    brain.save_vectors()
