import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from extraction.schema import InvoiceData

load_dotenv()

def get_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

def init_db():
    conn=get_connection()
    curr=conn.cursor()
    schema_path = ROOT_DIR / "storage" / "schema.sql"
    with schema_path.open("r", encoding="utf-8") as f:
        curr.execute(f.read())
    conn.commit()
    curr.close()
    conn.close()
    print("Database Initialised with all the tables in it ")


def save_invoice(data:InvoiceData,source_file_path:str)->int:
    conn=get_connection()
    curr=conn.cursor()
    curr.execute("""
        INSERT INTO invoices (vendor_name, invoice_number, invoice_date, tax_amount, total_amount, confidence_notes, source_file_path)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (
        data.vendor_name, data.invoice_number, data.invoice_date,
        data.tax_amount, data.total_amount, data.confidence_notes, source_file_path
    ))
    invoice_id = curr.fetchone()[0]

    for item in data.line_items:
        curr.execute("""
            INSERT INTO line_items (invoice_id, description, quantity, unit_price, amount)
            VALUES (%s, %s, %s, %s, %s)
        """, (invoice_id, item.description, item.quantity, item.unit_price, item.amount))

    conn.commit()
    curr.close()
    conn.close()
    return invoice_id

if __name__ == "__main__":
    init_db()
    print("Tables created successfully.")