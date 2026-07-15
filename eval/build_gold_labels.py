import json
import random
from pathlib import Path

ENTITIES_DIR = Path("data/raw/SROIE2019/train/entities")
IMG_DIR = Path("data/raw/SROIE2019/train/img")
OUTPUT_PATH = Path("data/eval_set/gold_labels.json")


def build_gold_labels(sample_size=50, seed=42):
    all_files = [f for f in ENTITIES_DIR.iterdir() if f.suffix == ".txt"]
    random.seed(seed)  # reproducible sample — same 50 every run
    selected = random.sample(all_files, min(sample_size, len(all_files)))

    gold_labels = []
    skipped = []

    for entity_file in selected:
        try:
            entity_data = json.loads(entity_file.read_text())

            img_path = IMG_DIR / entity_file.with_suffix(".jpg").name
            if not img_path.exists():
                skipped.append(entity_file.name)
                continue

            gold_labels.append({
                "file_path": img_path.as_posix(),
                "vendor_name": entity_data.get("company"),
                "invoice_date": entity_data.get("date"),
                "total_amount": entity_data.get("total"),
                # invoice_number and tax_amount intentionally omitted —
                # SROIE's ground truth does not include these fields
            })
        except (json.JSONDecodeError, KeyError):
            skipped.append(entity_file.name)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(gold_labels, indent=2))

    print(f"Built gold_labels.json with {len(gold_labels)} entries")
    if skipped:
        print(f"Skipped {len(skipped)} files due to missing image or parse errors: {skipped[:5]}...")


if __name__ == "__main__":
    build_gold_labels()