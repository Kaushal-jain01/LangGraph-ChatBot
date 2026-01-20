# backend.py

from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from dotenv import load_dotenv
import sqlite3
import requests
from pydantic import BaseModel, Field

load_dotenv()

# -------------------
# 1. LLM
# -------------------
llm = ChatNVIDIA(model = 'meta/llama-3.1-405b-instruct', temperature=0.7)

# -------------------
# 2. Tools
# -------------------
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """
    Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}
        
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA') 
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=A09H30H0VALNTUHM"
    r = requests.get(url)
    return r.json()



tools = [search_tool, get_stock_price, calculator]
llm_with_tools = llm.bind_tools(tools)

# -------------------
# 3. State
# -------------------
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# -------------------
# 4. Nodes
# -------------------
def chat_node(state: ChatState):
    """LLM node that may answer or request a tool call."""
    # print("\n▶️ Invoking chat_node...")
    messages = state["messages"]

    # for m in messages:
    #     m.pretty_print()

    response = llm_with_tools.invoke(messages)

    # print("response: ")
    # response.pretty_print()

    return {"messages": [response]}


tool_node = ToolNode(tools)

# -------------------
# 5. Checkpointer
# -------------------
conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

# -------------------
# 6. Graph
# -------------------
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")

graph.add_conditional_edges("chat_node",tools_condition)
graph.add_edge('tools', 'chat_node')

chatbot = graph.compile(checkpointer=checkpointer)

# -------------------
# 7. Helper
# -------------------
def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)


def retrieve_all_threads_by_userid(user_id: str) -> list:
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        metadata = checkpoint.metadata
        if metadata and metadata.get("user_id") == user_id:
            all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)

def generate_thread_title(new_id, user_query):
    class ThreadSchema(BaseModel):
        title: str = Field(description= 'Short 3-7 word title for the User Query')
    
    prompt = f"""
    You are a helpful AI assistant that creates conversation titles like ChatGPT.

    Examples:
    User query: How do I reset my password?
    Title: Password Reset Instructions

    User query: Can you help me plan a birthday party?
    Title: Planning a Birthday Party

    Now generate a concise and clear title (3 to 7 words) for this user query:

    User query: {user_query}"""

    structured_model = llm.with_structured_output(ThreadSchema)
    output = structured_model.invoke(prompt)

    return output.title