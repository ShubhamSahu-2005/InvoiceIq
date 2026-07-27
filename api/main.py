import tempfile
import sys
from pathlib import Path
from fastapi import FastAPI,UploadFile,File,HTTPException

import time
from typing import List
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from ingestion.ingest import ingest_document
from ingestion.guard import is_invoice_like
from extraction.agent import extract_invoice_data
from verifier.agent import verify_extraction
from storage.save import persist_verified_invoice
from storage.postgres_store import get_connection
from qa.agent import ask as qa_ask
from api.schema import UploadResponse,BatchUploadResponse,BatchUploadResult,InvoiceSummary,QuestionRequest,QuestionResponse

app=FastAPI(title="InvoiveIQ API",version="1.0")

app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/invoices/upload",response_model=UploadResponse)
async def upload_invoice(file:UploadFile=File(...)):
    suffix=Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False,suffix=suffix)as tmp:
        tmp.write(await file.read())
        tmp_path=tmp.name
    try:
        raw_text = ingest_document(tmp_path)

        if not is_invoice_like(raw_text):
            return UploadResponse(status="rejected", message="Document does not appear to be an invoice.")

        extracted = extract_invoice_data(raw_text)
        verification = verify_extraction(extracted, raw_text)

        if not verification.is_valid:
            return UploadResponse(
                status="verification_failed",
                data=extracted,
                message="; ".join(verification.issues_found) if verification.issues_found else "Verification failed."
            )

        invoice_id = persist_verified_invoice(extracted, source_file_path=file.filename)
        return UploadResponse(status="success", invoice_id=invoice_id, data=extracted)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True) 

@app.get("/invoices", response_model=list[InvoiceSummary])
def list_invoices(limit: int = 20, offset: int = 0):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, vendor_name, invoice_number, total_amount FROM invoices ORDER BY id DESC LIMIT %s OFFSET %s",
            (limit, offset)
        )
        rows = cur.fetchall()
    conn.close()
    return [InvoiceSummary(id=r[0], vendor_name=r[1], invoice_number=r[2], total_amount=r[3]) for r in rows]

@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM invoices WHERE id = %s", (invoice_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Invoice not found")

        cur.execute("SELECT description, quantity, unit_price, amount FROM line_items WHERE invoice_id = %s", (invoice_id,))
        items = cur.fetchall()
    conn.close()

    return {
        "id": row[0], "vendor_name": row[1], "invoice_number": row[2],
        "invoice_date": row[3], "tax_amount": row[4], "total_amount": row[5],
        "line_items": [{"description": i[0], "quantity": i[1], "unit_price": i[2], "amount": i[3]} for i in items]
    }

@app.post("/qa/ask", response_model=QuestionResponse)
def ask_question(request: QuestionRequest):
    try:
        answer = qa_ask(request.question)
        return QuestionResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

import time
from typing import List

@app.post("/invoices/upload-batch", response_model=BatchUploadResponse)
async def upload_invoices_batch(files: List[UploadFile] = File(...)):
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 files per batch.")

    results = []

    for file in files:
        suffix = Path(file.filename).suffix
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(await file.read())
                tmp_path = tmp.name

            raw_text = ingest_document(tmp_path)

            if not is_invoice_like(raw_text):
                results.append(BatchUploadResult(filename=file.filename, status="rejected", message="Not invoice-like."))
                continue

            extracted = extract_invoice_data(raw_text)
            verification = verify_extraction(extracted, raw_text)

            if not verification.is_valid:
                results.append(BatchUploadResult(
                    filename=file.filename, status="verification_failed",
                    message="; ".join(verification.issues_found) if verification.issues_found else "Verification failed."
                ))
                continue

            invoice_id = persist_verified_invoice(extracted, source_file_path=file.filename)
            results.append(BatchUploadResult(filename=file.filename, status="success", invoice_id=invoice_id))

        except Exception as e:
            results.append(BatchUploadResult(filename=file.filename, status="error", message=str(e)))
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)
            time.sleep(1.5)  # pace requests — same rate-limit lesson from the eval harness

    succeeded = sum(1 for r in results if r.status == "success")
    return BatchUploadResponse(
        total=len(files),
        succeeded=succeeded,
        failed=len(files) - succeeded,
        results=results
    )