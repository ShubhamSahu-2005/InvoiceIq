from pydantic import BaseModel
from typing import Optional,List
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from extraction.schema import InvoiceData

class UploadResponse(BaseModel):
    status: str  # "success", "rejected", "verification_failed"
    invoice_id: Optional[int] = None
    data: Optional[InvoiceData] = None
    message: Optional[str] = None


class InvoiceSummary(BaseModel):
    id: int
    vendor_name: Optional[str]
    invoice_number: Optional[str]
    total_amount: Optional[float]
    
class BatchUploadResult(BaseModel):
    filename: str
    status: str  # "success", "rejected", "verification_failed", "error"
    invoice_id: Optional[int] = None
    message: Optional[str] = None


class BatchUploadResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    results: List[BatchUploadResult]


class QuestionRequest(BaseModel):
    question: str


class QuestionResponse(BaseModel):
    answer: str