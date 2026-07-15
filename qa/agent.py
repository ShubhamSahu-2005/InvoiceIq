
from pathlib import Path
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from dotenv import load_dotenv
load_dotenv()
import sys
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from qa.qa_tools import TOOLS

llm=ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    
)
qa_agent=create_agent(
    model=llm,
    tools=TOOLS,
    system_prompt=(
         "You are an invoice intelligence assistant. Use the available tools to answer "
        "questions about invoices — exact lookups, content search, semantic search, or "
        "calculations. If no relevant data is found, say so clearly instead of guessing."
    )
)

def ask(question:str)->str:
    result=qa_agent.invoke(
        {
            "messages":[
                {
                    "role":"user",
                    "content":question
                }
            ]
        }
    )
    return result['messages'][-1].content


