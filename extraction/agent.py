from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from extraction.schema import InvoiceData
load_dotenv()
llm=ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
)

structured_llm=llm.with_structured_output(InvoiceData)

extraction_prompt = ChatPromptTemplate.from_messages([
    ("system", """You extract structured invoice data from OCR/PDF text.
The text may contain OCR errors, inconsistent number formatting (e.g. "193,00" vs "193.00"), and noise unrelated to the invoice.
Do not guess values that are not present in the text — leave them null instead.
If any field is uncertain or missing, mention it briefly in confidence_notes."""),
    ("human", "{raw_text}")
])

extraction_chain= extraction_prompt | structured_llm

def extract_invoice_data(raw_text: str) -> InvoiceData:
    return extraction_chain.invoke({"raw_text": raw_text})


if __name__ == "__main__":
    sample_text = """tan chay yee\nawe Copy ##*\nOJC MARKETING SDN BHD\nROC NO: 538358-H\nNO 2 & 4, JALAN BAYU 4,\nBANDAR SERI ALAM,\n81750 MASAI, JOHOR\nTel:07-388 2218 Fax:07-388 8218\nEmail: ng@ojegroup.com\nTAX INVOICE\nDate 1 15/01/2019 11:05:16 AM\nCashier : NG CHUAN MIN\nSales Persor : FATIN\nBill To : THE PEAK QUARRY WORKS\nAddress $e\nwBescription Oty. Price Amount\n000000111 1 193,00 193.00 SR\nKINGS SAFETY SHOES KWD 805,\nTotal GST @6%: 0.00\nTotal Inclusive GST: 193.00\nsiapcaeicecasrs ROUNE AMES, 10200014,\nTOTAL: 193,00\n9000000000004 318\nApproval Code:000 VJ 0\nGoods Sold Are Not Returnable & Refundable\n*+**Thank You. Please Come Again,****\n
"""
    result = extract_invoice_data(sample_text)
    print(result.model_dump_json(indent=2))
