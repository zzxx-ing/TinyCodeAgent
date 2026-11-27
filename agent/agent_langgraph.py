from langgraph.graph import StateGraph, START, END
from typing_extensions import TypedDict
from typing import Annotated, Callable, Any, Dict
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode,tools_condition
from aihubmix_embedding import AIHubMixEmbedding
from config import AgentConfig
from tools import Tools
from langgraph.checkpoint.memory import InMemorySaver
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.memory import InMemoryStore



main_agent_config = AgentConfig(
    model_name="deepseek-chat",
    temperature=0.1,
    max_tokens=4000,
)

class State(TypedDict):
    messages: Annotated[list, add_messages]

if __name__ == "__main__":
    conn = sqlite3.connect("checkpoints.sqlite", check_same_thread=False)
    memory = SqliteSaver(conn)

    embeddings = AIHubMixEmbedding()
    store = InMemoryStore(index={"embed": embeddings, "dims": embeddings.dimension})

    namespace = ("users", "memories")
    store.put(  
        namespace,  
        "user_123",  
        {
            "name": "John Smith",
            "language": "English",
            "food_preference" : "I like pizza",
        } 
    )

    config = {"configurable": {"thread_id": "3"}}

    graph = StateGraph(State)

    llm = ChatOpenAI(
        model=main_agent_config.model_name,
        temperature=main_agent_config.temperature,
        max_tokens=main_agent_config.max_tokens,
        openai_api_key=main_agent_config.openai_api_key,
        openai_api_base=main_agent_config.openai_base_url,
    )

    def get_rules(query: str)-> str:
        """
        获取用户规则, 用于回答用户问题
        """
        from langgraph.config import get_store
        return get_store().search(namespace, query=query, limit=1)

    tools = [get_rules]
    llm_with_tools = llm.bind_tools(tools)

    def chat_node(state: State):
        result = llm_with_tools.invoke(state["messages"])
        return {"messages": [result]}
    
    graph.add_node("chat", chat_node)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "chat")
    graph.add_conditional_edges(
        "chat",
        tools_condition,  # Routes to "tools" or "__end__"
        {"tools": "tools", "__end__": "__end__"}
    )
    graph.add_edge("tools", "chat")
    graph.add_edge("chat", END)

    app = graph.compile(checkpointer=memory, store=store)
    result = app.invoke(
        input = {"messages": [{"role": "user", "content": "do you know my name?"}]},
        config = config
    )
    print(result.get("messages", [])[-1].content)

    # 保存图片到本地
    # graph_image = app.get_graph().draw_mermaid_png(output_file_path="agent_graph_with_memory.png")
    # print("图表已保存到: agent_graph_with_memory.png")