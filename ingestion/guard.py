INVOICE_SIGNALS = [
    "invoice", "tax invoice", "bill to", "total", "gst", "vat",
    "amount due", "invoice no", "invoice number", "subtotal", "receipt",
    "cash bill", "document no", "cashier"
]

MIN_SIGNALS_REQUIRED=3

def is_invoice_like(text:str)->bool:
    """Cheap Keyword-based guard to reject clearly non-invoice documents
    before spending an extraction call on them."""
    text_lower=text.lower()
    matches=[signal for signal in INVOICE_SIGNALS if signal in text_lower]
    return len(matches)>=MIN_SIGNALS_REQUIRED

# if __name__ =="__main__":
#     sample="tan chay yee\nOJC MARKETING SDN BHD\nROC NO: 538358-H\nNO 2 & 4, JALAN BAYU 4,\nBANDAR SERI ALAM,\n81750 MASAI, JOHOR\nTel:07-388 2218 Fax:07-386 8218\nEmail: ng@ojegroup.com\nTAX INVOICE\nInvoice No\nPEGIV-1030765\nDate + 15/01/2019 11:05:16 AM\nCashier : NG CHUAN MIN\nSales Persor : FATIN\nBill To : THE PEAK QUARRY WORKS\nAddress\n__Description _S Price Amount\nTotal GST @6%:\nTotal Inclusive GST:\nid Amt:\nVISA CARD 193,\n9000000000004 318\nApproval Code:000 U0\nGoods Sold Are Not Returnable & Refundable\n*-+Thank You. Please Come Again.\n[Additional fields from alternate OCR pass]\nawe Copy ##*\nTel:07-388 2218 Fax:07-388 8218\nDate 1 15/01/2019 11:05:16 AM\nAddress $e\nwBescription Oty. Price Amount\n000000111 1 193,00 193.00 SR\nKINGS SAFETY SHOES KWD 805,\nTotal GST @6%: 0.00\nTotal Inclusive GST: 193.00\nsiapcaeicecasrs ROUNE AMES, 10200014,\nTOTAL: 193,00\nApproval Code:000 VJ 0\n*+"
#     print(is_invoice_like(sample))

#     sample2="""John Anderson
# Software Engineer

# Email: john.anderson@example.com | Phone: +1-555-123-4567 | Location: New York, USA

# Results-driven software engineer with 3 years of experience in Python, JavaScript, and SQL. Developed scalable web applications using React, Django, and PostgreSQL. Skilled in REST APIs, cloud deployment, Git, and Docker. Strong problem-solving, teamwork, and communication abilities with a passion for building efficient, user-focused software solutions."""
# print()
# print()
# print()
# print(is_invoice_like(sample2))