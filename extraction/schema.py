from pydantic import BaseModel, Field
from typing import List, Optional
class LineItem(BaseModel):
    description:str
    quantity:Optional[float]=None
    unit_price:Optional[float]=None
    amount:Optional[float]=None


class InvoiceData(BaseModel):
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    line_items: List[LineItem] = []
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None
    confidence_notes: Optional[str] = Field(
        default=None,
        description="Any fields you were unsure about or could not find in the source text"
    )