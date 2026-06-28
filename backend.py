from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages
from dotenv import load_dotenv

load_dotenv()

llm = ChatOpenAI()

class State(TypedDict):

    messages: Annotated[list[BaseMessage], add_messages]

def chat(state: State):
    messages = state['messages']
    response = llm.invoke(messages)
    return {"messages": [response]}

graph = StateGraph(State)
graph.add_node('chat', chat)

graph.add_edge(START, 'chat')
graph.add_edge('chat', END)

checkpointer = InMemorySaver()

chatbot = graph.compile(checkpointer=checkpointer)