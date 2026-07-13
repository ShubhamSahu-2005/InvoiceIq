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

data=InvoiceData.model_validate(
    {
  "vendor_name": "OJC MARKETING SDN BHD",
  "invoice_number": "PEGIV-1030765",
  "invoice_date": "15/01/2019",
  "line_items": [
    {
      "description": "KINGS SAFETY SHOES KWD 805",
      "quantity": 1,
      "unit_price": 193.0,
      "amount": 193.0
    }
  ],
  "tax_amount": 0.0,
  "total_amount": 193.0,
  "confidence_notes": "Some fields were extracted from an alternate OCR pass, but the primary text was used for most fields."
}
)


persist_verified_invoice(data=data,source_file_path=r'C:\Users\Shubham\Project\invoiceiq\data\raw\SROIE2019\test\img\X00016469670.jpg')