from pydantic import BaseModel,Field,field_validator

from datetime import date
from typing import Optional

class InvoiceQueryInput(BaseModel):
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    min_total: Optional[float] = Field(default=None, ge=0)
    max_total: Optional[float] = Field(default=None, ge=0)
    min_tax: Optional[float] = Field(default=None, ge=0)
    max_tax: Optional[float] = Field(default=None, ge=0)
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    uploaded_from: Optional[date] = None
    uploaded_to: Optional[date] = None

    @field_validator("max_total")
    @classmethod
    def check_total_range(cls,v,info):
        min_v=info.data.get("min_total")
        if v is not None and min_v is not None and v < min_v :
            raise ValueError("max_total cannot be less than min than min_total")
        return v
    
    @field_validator("date_to")
    @classmethod
    def check_date_range(cls, v, info):
        from_v = info.data.get("date_from")
        if v is not None and from_v is not None and v < from_v:
            raise ValueError("date_to cannot be before date_from")
        return v
    
class LineItemQueryInput(BaseModel):
    description_contains: str = Field(min_length=1)

