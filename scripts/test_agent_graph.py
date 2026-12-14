
from langchain_core.messages import HumanMessage, AIMessage

from app.guardrails.nemo_guard import initialize_rails
from app.agents.graph import agent_graph


def main():

    initialize_rails()

    config = {
        "configurable": {
            "thread_id": "mvgr_conversation_1"
        }
    }

    test_queries = [
        "Hello there?",
        "What entrance exam is required?",
        "Tell me a joke?",
    ]

    for query in test_queries:

        print("\n" + "=" * 60)
        print("USER:", query)

        result = agent_graph.invoke(
            {
                "current_query": query,
                "messages": [HumanMessage(content=query)],
            },
            config=config,
        )

        answer = result.get("answer", "")

        print("ANSWER:", answer)
        print("REWRITTEN QUERY:", result.get("rewritten_query"))
        print("INTENT:", result.get("intent"))
        print("STATUS:", result.get("status"))

        # Add the assistant response to checkpointed history
        agent_graph.update_state(
            config,
            {
                "messages": [AIMessage(content=answer)]
            },
        )


if __name__ == "__main__":
    main()
