from pathlib import Path
import sys
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from qa.agent import ask
from qa.qa_tools import query_line_items
from qa.qa_tools import semantic_search
# print(semantic_search.invoke({"query":"safety shoes"}))


print(ask("What's the total for invoice PEGIV-1030765?"))
print("---")
print(ask("Which invoices contain safety shoes?"))
print("---")
print(ask("Which invoices are about safety equipment?"))
print("---")
print(ask("What's my total spend across all invoices?"))
print("---")
print(ask("Which invoices mention spaceships?"))