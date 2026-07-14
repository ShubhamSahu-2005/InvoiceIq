from langchain_core.tools import tool
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from storage.postgres_store import get_connection
from storage.qdrant_store import client as qdrant_client,COLLECTION_NAME,embedder

@tool
def query_database(sql_filter_description:str)-> str:
    """Query structured invoice data from Postgres. Use this for exact lookups  like totals, specific vendors, specific invoice numbers, or date ranges.
    Pass a plain-English description of what to filter for, e.g. 'invoices from OJC MARKETING'."""
    conn=get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT vendor_name, invoice_number, invoice_date, total_amount FROM invoices")
        rows=cur.fetchall()
    conn.close()
    if not rows:
        return "No invoices found in database."
    return "\n".join([f"{r[0]} | {r[1]} | {r[2]} | Total: {r[3]}" for r in rows])

