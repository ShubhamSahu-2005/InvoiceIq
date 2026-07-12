import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from extraction.schema import InvoiceData
from verifier.rules import run_rule_checks

load_dotenv()

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY")
)


class VerificationResult(BaseModel):
    is_valid: bool
    issues_found: list[str] = Field(default_factory=list)
    retry_feedback: str | None = Field(
        default=None,
        description="Specific instructions for the extraction agent if it should retry"
    )


verify_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are verifying extracted invoice data against the original OCR source text.
The rule-based checks below already flagged specific issues. Confirm whether these are genuine
extraction errors or false alarms caused by OCR noise/formatting quirks.

If genuine errors exist, provide brief, specific retry_feedback telling the extraction agent
exactly what to re-check (e.g., "the total amount may use a comma as decimal separator, re-check
near the word TOTAL")."""),
    ("human", """SOURCE TEXT:
{source_text}

EXTRACTED DATA:
{extracted_data}

RULE CHECK RESULTS (failed checks only):
{failed_checks}""")
])

verify_chain = verify_prompt | llm.with_structured_output(VerificationResult)


def verify_extraction(data: InvoiceData | dict, source_text: str) -> VerificationResult:
    if isinstance(data, dict):
        data = InvoiceData.model_validate(data)

    rule_results = run_rule_checks(data, source_text)

    if rule_results["all_passed"]:
        return VerificationResult(is_valid=True, issues_found=[], retry_feedback=None)

    # escalate to LLM only for the failed checks
    failed = [k for k, v in rule_results.items() if v is False]
    return verify_chain.invoke({
        "source_text": source_text,
        "extracted_data": data.model_dump_json(),
        "failed_checks": ", ".join(failed)
    })


if __name__ == "__main__":
    pass  # tested via orchestrator in Module 6