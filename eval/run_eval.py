import json
import sys
from pathlib import Path
import time

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ingestion.ingest import ingest_document
from ingestion.guard import is_invoice_like
from extraction.agent import extract_invoice_data
from verifier.agent import verify_extraction


def load_gold_json(path="data/eval_set/gold_labels.json"):
    with open(path) as f:
        return json.load(f)


def compare_field(predicted, actual, tolerance=0.01):
    """Numeric fields get tolerance for float rounding; strings get exact match
    after normalization (case, whitespace)."""
    if actual is None:
        return None  # no ground truth to compare against
    if predicted is None:
        return False  # system failed to extract something we know exists

    try:
        return abs(float(predicted) - float(actual)) <= tolerance
    except (ValueError, TypeError):
        return str(predicted).strip().lower() == str(actual).strip().lower()


def run_evaluation(delay_seconds=2,max_retries=3):
    gold_set = load_gold_json()[:5]
    results = []

    for i, entry in enumerate(gold_set):
        file_path = entry["file_path"]
        print(f"Processing {i+1}/{len(gold_set)}: {file_path}")

        attempt = 0
        while attempt < max_retries:
            try:
                raw_text = ingest_document(file_path)

                if not is_invoice_like(raw_text):
                    results.append({"file": file_path, "status": "rejected_by_guard"})
                    break

                extracted = extract_invoice_data(raw_text)
                verification = verify_extraction(extracted, raw_text)

                field_results = {
                    "vendor_name": compare_field(extracted.vendor_name, entry.get("vendor_name")),
                    "invoice_date": compare_field(extracted.invoice_date, entry.get("invoice_date")),
                    "total_amount": compare_field(extracted.total_amount, entry.get("total_amount")),
                }
                evaluable = {k: v for k, v in field_results.items() if v is not None}
                all_fields_correct = all(evaluable.values()) if evaluable else None

                results.append({
                    "file": file_path,
                    "status": "processed",
                    "field_results": field_results,
                    "verifier_passed": verification.is_valid,
                    "all_fields_correct": all_fields_correct,
                })
                break  # success, exit retry loop

            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    wait = delay_seconds * (2 ** attempt)  # exponential backoff: 2s, 4s, 8s
                    print(f"  Rate limited, waiting {wait}s before retry...")
                    time.sleep(wait)
                    attempt += 1
                    continue
                results.append({"file": file_path, "status": "error", "error": str(e)})
                break

        time.sleep(delay_seconds)  # pace every document, not just after failures

    return results
    


def summarize(results):
    processed = [r for r in results if r["status"] == "processed"]
    total = len(results)

    print(f"\n=== EVAL SUMMARY ({total} documents) ===")
    print(f"Processed: {len(processed)}")
    print(f"Rejected by guard: {sum(1 for r in results if r['status'] == 'rejected_by_guard')}")
    print(f"Errors: {sum(1 for r in results if r['status'] == 'error')}")

    if not processed:
        print("No documents were successfully processed — nothing to score.")
        return

    full_doc_scores = [r["all_fields_correct"] for r in processed if r["all_fields_correct"] is not None]
    if full_doc_scores:
        full_doc_accuracy = sum(full_doc_scores) / len(full_doc_scores)
        print(f"\nFull-document accuracy (all evaluable fields correct): {full_doc_accuracy:.1%} ({sum(full_doc_scores)}/{len(full_doc_scores)})")

    print("\nPer-Field Accuracy:")
    field_names = ["vendor_name", "invoice_date", "total_amount"]
    for field in field_names:
        scored = [r["field_results"][field] for r in processed if r["field_results"].get(field) is not None]
        if scored:
            correct = sum(scored)
            print(f"  {field}: {correct}/{len(scored)} ({correct/len(scored):.1%})")
        else:
            print(f"  {field}: not evaluable (no ground truth available)")

    verifier_passed = [r["verifier_passed"] for r in processed]
    print(f"\nVerifier passed: {sum(verifier_passed)}/{len(verifier_passed)} ({sum(verifier_passed)/len(verifier_passed):.1%})")


if __name__ == "__main__":
    results = run_evaluation()
    summarize(results)

    with open("eval/results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nSaved detailed results to eval/results.json")