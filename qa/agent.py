import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from qa.tools import TOOLS

load_dotenv()

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY")
)

qa_agent = create_react_agent(llm, TOOLS)


def ask(question: str) -> str:
    result = qa_agent.invoke({"messages": [("human", question)]})
    return result["messages"][-1].content


if __name__ == "__main__":
    print(ask("What's the total amount for the OJC Marketing invoice?"))