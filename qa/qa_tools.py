from langchain_core.tools import tool
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from storage.postgres_store import get_connection
from storage.qdrant_store import client as qdrant_client,COLLECTION_NAME,embedder
from qa.schema import InvoiceQueryInput, LineItemQueryInput

@tool
def query_database(
    vendor_name:str=None,invoice_number:str=None,
    min_total:float=None,max_total: float = None,
    min_tax: float = None, max_tax: float = None,
    date_from: str = None, date_to: str = None,
    uploaded_from: str = None, uploaded_to: str = None
    )->str:
    """
    Query invoices from the PostgreSQL database using structured filters.
    Use this tool for exact lookups such as vendor name, invoice number,
    totals, tax amounts, and date ranges.
    """
    try:
        validated=InvoiceQueryInput(
        vendor_name=vendor_name, invoice_number=invoice_number,
        min_total=min_total, max_total=max_total,
        min_tax=min_tax, max_tax=max_tax,
        date_from=date_from, date_to=date_to,
        uploaded_from=uploaded_from, uploaded_to=uploaded_to )
    except Exception as e:
        return f"Invalid query parameters :{e}"
    conn=get_connection()
    query = "SELECT vendor_name, invoice_number, invoice_date, total_amount, tax_amount FROM invoices WHERE 1=1"
    params=[]
    if validated.vendor_name:
        query+=" AND vendor_name ILIKE %s"; params.append(f"%{validated.vendor_name}%")
    if validated.invoice_number:
        query += " AND invoice_number = %s"; params.append(validated.invoice_number)
    if validated.min_total is not None:
        query += " AND total_amount >= %s"; params.append(validated.min_total)
    if validated.max_total is not None:
        query += " AND total_amount <= %s"; params.append(validated.max_total)
    if validated.min_tax is not None:
        query += " AND tax_amount >= %s"; params.append(validated.min_tax)
    if validated.max_tax is not None:
        query += " AND tax_amount <= %s"; params.append(validated.max_tax)
    if validated.date_from:
        query += " AND invoice_date >= %s"; params.append(str(validated.date_from))
    if validated.date_to:
        query += " AND invoice_date <= %s"; params.append(str(validated.date_to))
    if validated.uploaded_from:
        query += " AND created_at >= %s"; params.append(str(validated.uploaded_from))
    if validated.uploaded_to:
        query += " AND created_at <= %s"; params.append(str(validated.uploaded_to))
    query += " LIMIT 50"

    with conn.cursor() as cur:
        cur.execute(query,params)
        rows=cur.fetchall()
    conn.close()
    return "\n".join([f"{r[0]} | {r[1]} | {r[2]} | Total: {r[3]} | Tax: {r[4]}"for r in rows])  if rows else "No matching invoices found."


@tool
def query_line_items(description_contains:str)->str:
    """se this for EXACT keyword/phrase matching in invoice line items — when the user's
    question uses specific words that would likely appear literally in the invoice text,
    e.g. 'invoices containing laptops', 'which invoices have safety shoes'.
    This does a direct text match, not a meaning-based search."""
    try:
        validated = LineItemQueryInput(description_contains=description_contains)
    except Exception as e:
        return f"Invalid query parameters: {e}"
    
    conn=get_connection()
    query="""
SELECT i.vendor_name, i.invoice_number, li.description, li.amount
        FROM line_items li JOIN invoices i ON li.invoice_id = i.id
        WHERE li.description ILIKE %s LIMIT 50

"""

    with conn.cursor() as cur:
        cur.execute(query, (f"%{validated.description_contains}%",))
        rows = cur.fetchall()
    conn.close()
    return "\n".join([f"{r[0]} | {r[1]} | {r[2]} | {r[3]}" for r in rows]) if rows else "No matching line items found."


SCORE_THRESHOLD=0.25

@tool
def semantic_search(query:str)->str:
    """Use this for MEANING-based search when the user's question describes a concept or
    category rather than exact words likely to appear in the text, e.g. 'invoices about
    office supplies', 'invoices related to safety equipment' (without the literal word
    'safety equipment' necessarily appearing). Prefer query_line_items first if the
    question uses a specific, literal term."""
    vector=embedder.encode(query).tolist()
    response=qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=5
    )
    results=response.points
    
    results=[r for r in results if r.score >= SCORE_THRESHOLD]
    
    if not results:
        return "No sufficiently relevant invoices found"
    conn=get_connection()
    output_blocks=[]
    with conn.cursor() as cur:
        for r in results:
            postgres_id=r.payload.get("postgres_id")
            cur.execute(
                """
 SELECT vendor_name, invoice_number, invoice_date, tax_amount, total_amount, source_file_path
                FROM invoices WHERE id = %s""",(postgres_id,)
            )
            row =cur.fetchone()
            if row:
                output_blocks.append(
                    f"Vendor: {row[0]}\nInvoice: {row[1]}\nDate: {row[2]}\n"
                    f"Tax: {row[3]} | Total: {row[4]}\nSource file: {row[5]}\n"
                    f"Matched content: {r.payload.get('summary')}\n"
                    f"(similarity: {r.score:.2f})"

                )
    conn.close()
    return "\n---\n".join(output_blocks) if output_blocks else "No matching invoices found."
    
@tool
def calculate(expression: str) -> str:
    """Perform a numeric calculation, e.g. summing totals across multiple invoices.
    Pass a plain arithmetic expression like '193.00 + 85.00 + 42.50'."""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"Could not calculate: {e}"

@tool
def aggregate_invoices(operation: str, vendor_name: str = None) -> str:
    """Perform an aggregation across invoices: 'sum', 'avg', 'count', 'max', or 'min'
    on total_amount. Optionally filter by vendor_name. Use this instead of manually
    summing numbers for questions like 'what's my total spend' or 'average invoice amount'."""
    valid_ops = {"sum": "SUM", "avg": "AVG", "count": "COUNT", "max": "MAX", "min": "MIN"}
    op = valid_ops.get(operation.lower())
    if not op:
        return f"Invalid operation '{operation}'. Choose from: sum, avg, count, max, min."

    conn = get_connection()
    query = f"SELECT {op}(total_amount) FROM invoices WHERE 1=1"
    params = []
    if vendor_name:
        query += " AND vendor_name ILIKE %s"
        params.append(f"%{vendor_name}%")

    with conn.cursor() as cur:
        cur.execute(query, params)
        result = cur.fetchone()[0]
    conn.close()
    return f"{operation.capitalize()} of total_amount: {result}"
TOOLS = [query_database, semantic_search, calculate,aggregate_invoices]