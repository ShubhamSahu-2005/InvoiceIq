import re
import pytesseract
import sys
from pathlib import Path
from PIL import Image
from langchain_community.document_loaders import PyMuPDFLoader

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ingestion.guard import is_invoice_like


def clean_ocr_text(text: str) -> str:
    text = re.sub(r'\*{2,}.*?\*{2,}', '', text)
    text = re.sub(r'\n{2,}', '\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


def merge_ocr_passes(text_psm4: str, text_psm6: str) -> str:
    lines_psm4 = set(line.strip() for line in text_psm4.split('\n') if line.strip())
    unique_psm6_lines = [
        line for line in text_psm6.split('\n')
        if line.strip() and line.strip() not in lines_psm4
    ]
    combined = text_psm4 + "\n[Additional fields from alternate OCR pass]\n" + "\n".join(unique_psm6_lines)
    return combined


def ocr_image(image_path):
    image = Image.open(image_path)
    text_psm4 = clean_ocr_text(pytesseract.image_to_string(image, config='--psm 4'))
    text_psm6 = clean_ocr_text(pytesseract.image_to_string(image, config='--psm 6'))
    return merge_ocr_passes(text_psm4, text_psm6)


def extract_pdf_text(pdf_path):
    loader = PyMuPDFLoader(pdf_path)
    docs = loader.load()
    return " ".join([doc.page_content for doc in docs])


def ingest_document(file_path):
    if file_path.lower().endswith(('.jpg', '.jpeg', '.png')):
        return ocr_image(file_path)
    elif file_path.lower().endswith('.pdf'):
        return extract_pdf_text(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_path}")


if __name__ == "__main__":
    result = ingest_document(file_path=r'C:\Users\Shubham\Project\invoiceiq\data\raw\SROIE2019\train\img\X00016469612.jpg')
    if not is_invoice_like(result):
        raise ValueError("Document does not appear to be an invoice — skipping extraction.")
    print(result)