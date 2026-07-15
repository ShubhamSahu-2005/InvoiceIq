from langchain_core.tools import tool
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from storage.postgres_store import get_connection
from storage.qdrant_store import client as qdrant_client,COLLECTION_NAME,embedder
from qa.tools import InvoiceQueryInput,LineItemQueryInput

@tool
def query_database(
    vendor_name:str=None,invoice_number:str=None,
    min_total:float=None,max_total: float = None,
    min_tax: float = None, max_tax: float = None,
    date_from: str = None, date_to: str = None,
    uploaded_from: str = None, uploaded_to: str = None
    )->str:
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
        query+="AND vendor_name ILIKE %s"; params.append(f"%{validated.vendor_name}%")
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
    """Search line items by description content, e.g. 'laptops', 'safety shoes'."""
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


SCORE_THRESHOLD=0.5

@tool
def semantic_search(query:str)->str:
    """Search invoices by meaning/content, not exact fields. Use this when the question
    is about what an invoice is about — e.g. 'invoices mentioning safety equipment' —
    rather than an exact structured field."""
    vector=embedder.encode(query).tolist()
    results=qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=5
    )
    results=[r for r in results if r.score >= SCORE_THRESHOLD]
    if not results:
        return "No sufficiently relevant invoices found"
    conn=get_connection()
    output_blocks=[]
    with conn.cursor as cur:
        for r in results:
            postgres_id=r.payload.get("postgres_id")
            cur.execute(
                """
 SELECT vendor_name, invoice_number, invoice_date, tax_amount, total_amount, source_file_path
                FROM invoices WHERE id = %s""",(postgres_id)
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


TOOLS = [query_database, semantic_search, calculate]