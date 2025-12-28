import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter 
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# Load environment variables
load_dotenv()

# Configuration
DATA_PATH = "data/knowledge_base"
DB_PATH = "chroma_db"

def get_vectorstore():
    """
    Helper to get the database instance so we don't reload the model every time.
    """
    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return Chroma(persist_directory=DB_PATH, embedding_function=embedding_model)

def ingest_single_pdf(file_path):
    """
    Required by Frontend: Ingests a SINGLE PDF file into the vector DB.
    Returns True if successful, False otherwise.
    """
    try:
        if not os.path.exists(file_path):
            print(f" File not found: {file_path}")
            return False

        print(f"Loading file: {file_path}")
        loader = PyPDFLoader(file_path)
        documents = loader.load()

        if not documents:
            print("PDF appears to be empty.")
            return False

        # Split Text
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        splits = text_splitter.split_documents(documents)
        print(f"Split into {len(splits)} chunks.")

        # Add to Vector DB
        vectorstore = get_vectorstore()
        vectorstore.add_documents(splits)
        
        print(f" Successfully ingested: {os.path.basename(file_path)}")
        return True

    except Exception as e:
        print(f" Error in ingest_single_pdf: {e}")
        return False

def ingest_documents():
    """
    (Optional) Batch ingests ALL documents in the data folder.
    Useful if you want to preload data manually.
    """
    documents = []
    
    if not os.path.exists(DATA_PATH):
        print(f" Error: Directory '{DATA_PATH}' not found.")
        return

    files = [f for f in os.listdir(DATA_PATH) if f.endswith(".pdf")]
    if not files:
        print(f" No PDF files found in '{DATA_PATH}'.")
        return

    print(f" Found {len(files)} documents. Loading...")

    for file in files:
        file_path = os.path.join(DATA_PATH, file)
        # Reuse the single ingest function to keep logic consistent
        ingest_single_pdf(file_path)

if __name__ == "__main__":
    ingest_documents()