import pytesseract
from PIL import Image
from langchain_community.document_loaders import PyMuPDFLoader
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def ocr_image(image_path):
    text_psm6 = pytesseract.image_to_string(image_path, config='--psm 6')
    text_psm4 = pytesseract.image_to_string(image_path, config='--psm 4')
    combined = text_psm6 + "\n---\n" + text_psm4
    return combined

def extract_pdf_text(pdf_path):
    loader=PyMuPDFLoader(pdf_path)
    docs=loader.load()
    return " ".join([doc.page_content for doc in docs])
def ingest_document(file_path):
    if file_path.lower().endswith(('.jpg', '.jpeg', '.png')):
        return ocr_image(file_path)
    elif file_path.lower().endswith('.pdf'):
        return extract_pdf_text(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_path}")
    

if __name__ == "__main__":
    result = ingest_document(file_path=r'C:\Users\Shubham\Project\invoiceiq\data\raw\SROIE2019\train\img\X00016469619.jpg')
    print(result)