import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from ingestion.ingest import ingest_document
from extraction.agent import extract_invoice_data

with open("data/eval_set/gold_labels.json") as f:
    gold_set = json.load(f)

with open("eval/results.json") as f:
    results = json.load(f)

failed_files = [
    "data/raw/SROIE2019/train/img/X51005361900.jpg",
    "data/raw/SROIE2019/train/img/X51006350763.jpg",
    "data/raw/SROIE2019/train/img/X51006311767.jpg",
]

for fname in failed_files:
    gold_entry = next(g for g in gold_set if g["file_path"] == fname)
    print(f"File: {fname}")
    print(f"  Gold vendor_name: {gold_entry['vendor_name']}")


for fname in failed_files:
    raw_text = ingest_document(fname)
    extracted = extract_invoice_data(raw_text)
    print(f"\nFile: {fname}")
    print(f"  Extracted vendor_name: {extracted.vendor_name}")