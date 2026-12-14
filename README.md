# 🎓 MVGR College AI Assistant

An AI-powered college information chatbot built using **Retrieval-Augmented Generation (RAG), LangGraph, FastAPI, and Streamlit**.

The assistant answers questions about MVGR College, including admissions, eligibility, courses, fees, placements, facilities, and academics. It retrieves relevant information from a college knowledge base and generates context-grounded responses using an LLM.

---

## 🚀 Features

- **Retrieval-Augmented Generation:** Generates answers using retrieved college information.
- **Hybrid Search:** Combines vector retrieval and BM25 keyword search.
- **Reciprocal Rank Fusion (RRF):** Combines results from multiple retrieval methods.
- **FlashRank Reranking:** Reranks retrieved documents for improved relevance.
- **Multiple Embedding Providers:** Gemini as the primary provider and Sentence Transformers as fallback.
- **Embedding Model Registry:** Tracks embedding configurations and keeps incompatible vector dimensions in separate ChromaDB collections.
- **Agentic Workflow:** Uses LangGraph for query planning, routing, retrieval, evidence checks, and response generation.
- **Input Guardrails:** Handles supported greetings, off-topic queries, and known jailbreak phrases.
- **Source References:** Returns retrieved document references with generated answers.
- **FastAPI Backend:** Provides a REST API for chatbot interaction.
- **Streamlit Frontend:** Provides an interactive chat interface with conversation switching and source display.
- **Observability:** Integrates Logfire for application logging.

---

## 🏗️ Architecture

### System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Frontend]
    B --> C[FastAPI REST API]
    C --> D[LangGraph Agent]

    D --> E[Input Guardrails]
    E --> F[Query Planner]

    F -->|Conversational| G[Direct Response]
    F -->|Out of Scope| G
    F -->|College Query| H[Hybrid Retrieval]

    H --> I[Vector Search]
    H --> J[BM25 Search]

    I --> K[Reciprocal Rank Fusion]
    J --> K

    K --> L[FlashRank Reranking]
    L --> M[Context Builder]
    M --> N[Evidence Validation]
    N --> O[Groq LLM]

    O --> P[Generated Answer]
    G --> P

    P --> Q[Answer and Sources]
    Q --> B
```

### Agent Workflow

```mermaid
flowchart TD
    A[START] --> B[Input Guardrail]
    B -->|Blocked| Z[END]
    B -->|Passed| C[Query Planner]

    C -->|Conversational| D[Response Node]
    C -->|Out of Scope| D
    C -->|College Query| E[Retrieval Node]

    E --> F[Evidence Validation]
    F --> G[Generation Node]
    D --> Z
    G --> Z
```

---

## 🧰 Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Agent Framework | LangGraph |
| LLM Integration | LangChain |
| LLM Provider | Groq |
| Generation Model | GPT-OSS-120B |
| Primary Embeddings | Google Gemini |
| Fallback Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25 |
| Fusion Strategy | Reciprocal Rank Fusion |
| Reranking | FlashRank |
| Input Guardrails | NeMo Guardrails / deterministic rules |
| Data Validation | Pydantic |
| Observability | Logfire |

---

## 📁 Project Structure

```text
Rag-Dataset-Chatbot/
│
├── app/
│   ├── agents/
│   │   ├── nodes/
│   │   │   ├── guardrail_node.py
│   │   │   ├── planner_node.py
│   │   │   ├── retrieve_node.py
│   │   │   ├── evidence_node.py
│   │   │   └── generate_node.py
│   │   ├── graph.py
│   │   └── state.py
│   │
│   ├── api/
│   │   └── routes/
│   │       └── chat.py
│   │
│   ├── guardrails/
│   ├── schemas/
│   ├── services/
│   │   ├── embeddings/
│   │   ├── retrieval/
│   │   └── generation/
│   │
│   ├── config.py
│   └── main.py
│
├── frontend/
│   └── streamlit_app.py
│
├── scripts/
│
├── data/
│
├── notebooks/
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

*Note: This structure represents the main application modules. Additional files and directories may exist in the repository.*

---

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Rag-Dataset-Chatbot
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv College_ChatBot
.\College_ChatBot\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

Install the frontend dependencies if they are not already included:

```powershell
pip install streamlit requests
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Example:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

GEMINI_API_KEY=your_gemini_api_key

LOGFIRE_TOKEN=your_logfire_token

CHAT_API_URL=http://127.0.0.1:8000/chat/
```

Make sure the environment variable names match those used in your `app/config.py` and embedding configuration.

**Never commit API keys or secrets to GitHub.**

### 5. Start the FastAPI backend

```powershell
uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the Streamlit frontend

Open another terminal and activate the same virtual environment.

```powershell
streamlit run frontend/streamlit_app.py
```

Streamlit will provide a local browser URL, usually:

```text
http://localhost:8501
```

---

## 🔌 API Documentation

### POST `/chat/`

Accepts a user query and returns an AI-generated response with source references.

**Request Body**

```json
{
  "query": "What entrance exam is required for B.Tech admission?"
}
```

**Successful Response**

```json
{
  "answer": "B.Tech admission at MVGR College is based on a rank obtained in AP EAPCET or another applicable state-level entrance examination.",
  "status": "success",
  "sources": [
    {
      "source_number": 1,
      "faq_id": "mvgr_faq_038",
      "source": "mvgr_college_faq_dataset.json",
      "source_url": null
    }
  ],
  "model": "openai/gpt-oss-120b",
  "provider": "sentence-transformers"
}
```

*The response above is illustrative. Actual answers and source references depend on the retrieved knowledge-base documents and active embedding provider.*

### Request Validation

| Field | Type | Validation |
|---|---|---|
| query | String | Required |
| Minimum length | 1 | Character |
| Maximum length | 1000 | Characters |

### HTTP Status Codes

| Status | Description |
|---|---|
| 200 | Request processed successfully |
| 400 | Invalid request |
| 422 | Request validation failed |
| 500 | Internal server error |

### Test using cURL

```bash
curl -X POST "http://127.0.0.1:8000/chat/" \
  -H "Content-Type: application/json" \
  -d "{\"query\":\"What courses are offered at MVGR?\"}"
```

### Test using Python

```python
import requests

url = "http://127.0.0.1:8000/chat/"

payload = {
    "query": "What is the B.Tech admission process?"
}

response = requests.post(
    url,
    json=payload,
    timeout=60
)

response.raise_for_status()

print(response.json())
```

---

## 🧠 Retrieval Pipeline

The retrieval system combines multiple retrieval strategies to improve the quality of retrieved college information.

1. **Query Processing:** The planner rewrites follow-up questions into standalone queries.
2. **Vector Retrieval:** Finds semantically similar documents using the configured embedding provider.
3. **BM25 Retrieval:** Finds documents using keyword relevance.
4. **Reciprocal Rank Fusion:** Combines rankings from vector and keyword retrieval.
5. **FlashRank:** Reranks candidate documents.
6. **Context Building:** Constructs context from the selected documents.
7. **Evidence Validation:** Checks that retrieved context and source references are available.
8. **Response Generation:** Generates a response using the retrieved context.

### Embedding Strategy

The application supports two embedding providers:

- **Gemini:** Primary embedding provider.
- **Sentence Transformers:** Fallback embedding provider using `all-mpnet-base-v2`.

Separate ChromaDB collections are maintained for different embedding models because their vector dimensions are incompatible.

---

## 🖥️ Frontend Features

The Streamlit application provides:

- Interactive chatbot interface.
- Suggested college-related questions.
- Multiple conversations within the active session.
- Sidebar conversation switching.
- Clear current conversation.
- Expandable source references.
- Model and embedding provider information.
- Loading indicators and API error handling.

---

## 🔒 Current Limitations and Future Improvements

The project is functional, but additional work is needed before production deployment.

- [ ] Persistent conversation storage using SQLite or PostgreSQL.
- [ ] Unique conversation IDs and isolated LangGraph threads for multiple users.
- [ ] Conversation history passed to the backend for contextual follow-up questions.
- [ ] Stronger semantic relevance validation.
- [ ] Claim-level source verification and output guardrails.
- [ ] More comprehensive prompt-injection protection.
- [ ] Authentication and authorization.
- [ ] Automated unit, integration, and retrieval evaluation tests.
- [ ] Docker-based deployment.
- [ ] Production hosting for FastAPI and Streamlit.

---

## ▶️ Example Questions

- What is the B.Tech admission process?
- Which entrance examination is required?
- What is the lateral-entry admission process?
- What courses are offered at MVGR?
- What placement opportunities are available?
- What facilities are available for students?

---

## 👨‍💻 Project Goal

This project demonstrates the development of a knowledge-grounded college assistant using modern AI engineering techniques, including RAG, hybrid information retrieval, agentic workflows, LLM integration, API development, and frontend integration.

**Built with Python, LangGraph, FastAPI, ChromaDB, and Streamlit.**
