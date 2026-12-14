from app.services.generation.rag_service import answer_query

result = answer_query(
    "What is the admission process for B.Tech at MVGR?"
)

print(result)