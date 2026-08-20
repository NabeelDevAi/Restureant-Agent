import random
from typing import TypedDict, Annotated
from dotenv import load_dotenv

load_dotenv()

from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage
from langgraph.graph.message import add_messages


####################################
# STATE = MEMORY
####################################

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


####################################
# TOOLS
####################################

@tool
def get_weather(city: str) -> str:
    """Get weather for a city"""

    return random.choice([
        f"{city} is sunny 28°C",
        f"{city} is cloudy 22°C",
        f"{city} is raining 19°C"
    ])


@tool
def get_time(city: str) -> str:
    """Get current time of a city"""

    return random.choice([
        f"Current time in {city} is 2:15 PM",
        f"Current time in {city} is 9:40 AM",
        f"Current time in {city} is 11:05 PM"
    ])


tools = [get_weather, get_time]


####################################
# LLM + TOOL BINDING
####################################

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

llm = llm.bind_tools(tools)

system_prompt = """
You are a STRICT tool-only agent.

You ONLY have:

- get_weather
- get_time

Rules:

If user asks anything except weather or time:

Reply EXACTLY:

I can only help with weather or time.

Never answer from your own knowledge.
"""


####################################
# AGENT NODE
####################################

def agent(state: AgentState):

    messages = state["messages"]

    response = llm.invoke(
        [("system", system_prompt)] + messages
    )

    return {"messages": [response]}


####################################
# ROUTER
####################################

def route(state: AgentState):

    last = state["messages"][-1]

    if last.tool_calls:
        return "tools"

    return END


####################################
# GRAPH
####################################

builder = StateGraph(AgentState)

builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))

builder.set_entry_point("agent")

builder.add_conditional_edges(
    "agent",
    route
)

builder.add_edge("tools", "agent")

graph = builder.compile()


####################################
# CHAT LOOP
####################################

print("\nAgent started. Ask weather or time.\n")

state = {"messages": []}

while True:

    user = input("You: ")

    if user.lower() == "exit":
        break

    state["messages"].append(HumanMessage(content=user))

    state = graph.invoke(state)

    print("\nAgent:", state["messages"][-1].content)
