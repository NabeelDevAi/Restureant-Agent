import random, uuid
from typing import TypedDict, Annotated
from dotenv import load_dotenv
load_dotenv()

from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph.message import add_messages

################################
# STATE
################################

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    active_agent: str | None
    weather_memory: dict
    order_memory: dict


################################
# TOOLS (DUMMY)
################################

@tool
def get_weather(city: str):
    """Get weather"""
    return f"{city} weather {random.randint(20,35)}°C"

@tool
def get_time(city: str):
    """Get time"""
    return f"{city} time {random.randint(1,12)}:{random.randint(10,59)}"

@tool
def save_order(details: str):
    """Save order"""
    token = str(uuid.uuid4())[:8]
    with open("orders.txt","a") as f:
        f.write(f"{token} | {details}\n")
    return f"Order token {token}"


################################
# MODELS
################################

classifier = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

weather_llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0).bind_tools(
    [get_weather,get_time]
)

order_llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0).bind_tools(
    [save_order]
)


################################
# INTENT CLASSIFIER
################################

def classify(text):

    prompt = f"""
Classify user intent.

Return ONLY one word:
weather
order
chit
unknown

User: {text}
"""

    return classifier.invoke(prompt).content.strip().lower()


################################
# SUPERVISOR (router only)
################################

def supervisor(state: AgentState):

    last = state["messages"][-1]
    if last.type != "human":
        return {}

    intent = classify(last.content)

    print("[INTENT]", intent)

    if intent in ["weather","order"]:
        state["active_agent"] = intent
        return {}

    return {
        "messages":[AIMessage(content="I only support weather and food orders.")]
    }


################################
# WEATHER AGENT
################################

def weather_agent(state):

    last = state["messages"][-1].content.lower()

    # cross jump
    if "order" in last or "pizza" in last:
        state["active_agent"]="order"
        return {}

    response = weather_llm.invoke(state["messages"])

    # force tool usage
    if not response.tool_calls:
        state["active_agent"]=None
        return {"messages":[AIMessage(content="Ask only weather or time.")]}

    state["active_agent"]=None
    return {"messages":[response]}


################################
# ORDER AGENT
################################

def order_agent(state):

    system = """
You ONLY do ordering.

Products:
Pizza
Burger
Pasta

Collect product quantity name.

When complete call save_order.

If user asks weather -> stop.
"""

    last = state["messages"][-1].content.lower()

    # cross jump
    if "weather" in last or "time" in last:
        state["active_agent"]="weather"
        return {}

    response = order_llm.invoke([("system",system)] + state["messages"])

    if response.tool_calls:
        state["active_agent"]=None

    return {"messages":[response]}


################################
# ROUTER
################################

def router(state):

    a = state["active_agent"]

    if a=="weather": return "weather"
    if a=="order": return "order"

    return "supervisor"


################################
# GRAPH
################################

builder = StateGraph(AgentState)

builder.add_node("supervisor", supervisor)
builder.add_node("weather", weather_agent)
builder.add_node("order", order_agent)
builder.add_node("weather_tools", ToolNode([get_weather,get_time]))
builder.add_node("order_tools", ToolNode([save_order]))

builder.set_entry_point("supervisor")

builder.add_conditional_edges("supervisor", router)

builder.add_conditional_edges("weather",
    lambda s: "weather_tools" if s["messages"][-1].tool_calls else END)

builder.add_conditional_edges("order",
    lambda s: "order_tools" if s["messages"][-1].tool_calls else END)

builder.add_edge("weather_tools","weather")
builder.add_edge("order_tools","order")

graph = builder.compile()


################################
# CHAT LOOP
################################

state = {
    "messages":[],
    "active_agent":None,
    "weather_memory":{},
    "order_memory":{}
}

print("\nAGENT SYSTEM READY\n")

while True:

    user = input("You: ")

    if user=="exit":
        break

    state["messages"].append(HumanMessage(content=user))

    for event in graph.stream(state):
        for v in event.values():
            if v and "messages" in v:
                state["messages"].extend(v["messages"])

    print("\nBot:",state["messages"][-1].content)
