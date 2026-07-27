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



