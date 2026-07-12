import re
from extraction.schema import InvoiceData

def normalise_number(value:str)->float:
    """"handles OCR quirks like '193,00' vs '193.00'"""
    if value is None:return None

    cleaned=re.sub(r'[^\d.,]', '', str(value))
    cleaned = cleaned.replace(',', '.') if cleaned.count(',') == 1 and cleaned.count('.') == 0 else cleaned.replace(',', '')
    try:
        return float(cleaned)
    except ValueError:
        return None

def check_presence(value: str, source_text: str) -> bool:
    """Check if a value (or close variant) appears in the source text."""
    if value is None:
        return True  # nothing to verify, extraction already flagged this as null
    value_clean = str(value).strip()
    return value_clean in source_text   


def check_arithmetic(data: InvoiceData) -> bool:
    """Check if line items roughly sum to the total (allowing for tax)."""
    if not data.line_items or data.total_amount is None:
        return True  # not enough data to check, don't fail on missing info
    line_sum = sum(item.amount or 0 for item in data.line_items)
    tax = data.tax_amount or 0
    expected_total = line_sum + tax
    return abs(expected_total - data.total_amount) < 1.0 


def run_rule_checks(data: InvoiceData, source_text: str) -> dict:
    """Returns a dict of field -> pass/fail, plus overall confidence."""
    results = {
        "vendor_name_found": check_presence(data.vendor_name, source_text),
        "invoice_number_found": check_presence(data.invoice_number, source_text),
        "total_amount_found": check_presence(str(data.total_amount), source_text) if data.total_amount else True,
        "arithmetic_consistent": check_arithmetic(data),
    }
    results["all_passed"] = all(results.values())
    return results