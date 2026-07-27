import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from extraction.schema import InvoiceData
from storage.postgres_store import save_invoice
from storage.qdrant_store import save_invoice_embeddings

def persist_verified_invoice(data:InvoiceData,source_file_path)->int:
    postgres_id=save_invoice(data,source_file_path)
    save_invoice_embeddings(data,postgres_id)
    return postgres_id
