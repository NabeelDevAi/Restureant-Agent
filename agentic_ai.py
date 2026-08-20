import re
from typing import TypedDict
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

from tools.menu_tools import show_menu
from tools.order_tools import place_order, track_order
from tools.feedback_tools import file_feedback

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-nano",temperature=0)

# ---------------- MEMORY ----------------

SESSION = {
    "mode": None,
    "order": {"items":None,"name":None,"phone":None},
    "feedback": {"order":None,"name":None,"msg":None}
}

class AgentState(TypedDict):
    input:str
    output:str

# ---------------- AGENT ----------------

def detect_intent(text):

    prompt=f"""
Classify intent ONLY:

menu | order | track | feedback | chat

User: {text}

Return one word.
"""

    return llm.invoke(prompt).content.strip().lower()

# ---------------- NODE ----------------

def agent_node(state:AgentState):

    text=state["input"]

    if not SESSION["mode"]:
        SESSION["mode"]=detect_intent(text)

    mode=SESSION["mode"]

    # ---------- MENU ----------
    if mode=="menu":
        SESSION["mode"]=None
        return {"output":show_menu()}

    # ---------- ORDER ----------
    if mode=="order":

        nums=re.findall(r"\d+",text)
        if nums:
            SESSION["order"]["items"]=[int(nums[0])]

        phone=re.search(r"\d{7,}",text)
        if phone:
            SESSION["order"]["phone"]=phone.group()

        words=text.split()
        for w in words:
            if w.isalpha() and len(w)>2:
                SESSION["order"]["name"]=w.title()
                break

        miss=[]
        for k in SESSION["order"]:
            if not SESSION["order"][k]:
                miss.append(k)

        if miss:
            return {"output":f"Need {', '.join(miss)}"}

        r=place_order(
            SESSION["order"]["name"],
            SESSION["order"]["phone"],
            SESSION["order"]["items"]
        )

        SESSION["mode"]=None
        SESSION["order"]={"items":None,"name":None,"phone":None}

        return {"output":r}

    # ---------- TRACK ----------
    if mode=="track":

        nums=re.findall(r"\d+",text)
        if not nums:
            return {"output":"Provide order id"}

        SESSION["mode"]=None
        return {"output":track_order(int(nums[0]))}

    # ---------- FEEDBACK ----------
    if mode=="feedback":

        nums=re.findall(r"\d+",text)
        if nums:
            SESSION["feedback"]["order"]=int(nums[0])

        words=text.split()
        if len(words)>3:
            SESSION["feedback"]["msg"]=" ".join(words)

        if not SESSION["feedback"]["order"]:
            return {"output":"Need order id + message"}

        r=file_feedback(
            SESSION["feedback"]["order"],
            "Guest",
            SESSION["feedback"]["msg"]
        )

        SESSION["mode"]=None
        SESSION["feedback"]={"order":None,"name":None,"msg":None}

        return {"output":r}

    # ---------- CHAT ----------
    SESSION["mode"]=None
    return {"output":"Hi! You can order, see menu, track orders or give feedback."}

# ---------------- GRAPH ----------------

graph=StateGraph(AgentState)
graph.add_node("agent",agent_node)
graph.set_entry_point("agent")
graph.add_edge("agent",END)

app=graph.compile()

def agent_response(text):
    return app.invoke({"input":text})["output"]
