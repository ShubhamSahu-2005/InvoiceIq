import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from sentence_transformers import SentenceTransformer

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from extraction.schema import InvoiceData

load_dotenv()

client = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))
embedder = SentenceTransformer("all-MiniLM-L6-v2")

COLLECTION_NAME = "invoices"

def init_collection():
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=384,distance=Distance.COSINE)
    )

def invoice_to_text(data: InvoiceData) -> str:
    """Build a natural-language summary of the invoice for embedding."""
    items_desc = ", ".join([item.description for item in data.line_items]) if data.line_items else "no line items"
    return (
        f"Invoice from {data.vendor_name}, number {data.invoice_number}, "
        f"dated {data.invoice_date}. Items: {items_desc}. "
        f"Total amount: {data.total_amount}.Tax:{data.tax_amount}. Notes: {data.confidence_notes or 'none'}."
    )

def save_invoice_embeddings(data:InvoiceData, postgres_id:int):
    text=invoice_to_text(data)
    vector=embedder.encode(text).tolist()
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            PointStruct(
                id=postgres_id,
                vector=vector,
                payload={
                    "postgres_id":postgres_id,
                    "vendor_name":data.vendor_name,
                    "total_amount":data.total_amount ,
                    "summary":text              
                     
                      }
            )
        ]
    )
if __name__=="__main__":
   init_collection()
 
   print("Qdrant collection initialised")