# Enterprise Data Engineering Transformation Assistant

A production-ready, modular, and extensible multi-agent AI system designed for clinical study data conversion. The assistant ingests Source-to-Target Mapping (STTM) sheets (CSV, Excel, Word, PDF) and automatically generates code conversions (Python, Java, PySpark, SQL), unit test suites, safety validation checks, and lineage documentation.

---

## Architecture Design

The system runs on **LangGraph** orchestrating 10 independent agents, backed by a unified **Context Layer**, **Neo4j Knowledge Graph**, **Qdrant Vector Database**, and **RDFLib Ontology Framework**.

```mermaid
graph TD
    UserQuery[User Question] --> IntentAgent[Intent Agent]
    
    subgraph Data Retrieval Phase
        IntentAgent --> RAGAgent[Retrieval Agent]
        IntentAgent --> OntAgent[Ontology Agent]
        IntentAgent --> KGAgent[Knowledge Graph Agent]
    end
    
    RAGAgent --> ContextLayer[Context Consolidator]
    OntAgent --> ContextLayer
    KGAgent --> ContextLayer
    
    ContextLayer --> Planner[Planning Agent]
    Planner --> Generator[Code Generator]
    Generator --> Validator[Validation Agent]
    
    Validator -- Needs Correction --> Generator
    Validator -- Passed Check --> Tester[Testing Agent]
    
    Tester --> DocAgent[Documentation Agent]
    DocAgent --> UserResponse[Final Code & Docs Response]
```

---

## Core Technologies
- **LangGraph**: Orchestrates self-correcting routing loops between independent agents.
- **FastAPI**: Main REST API host.
- **Qdrant**: Stores semantic vector embeddings of mapping rules. Runs in-memory out-of-the-box.
- **Neo4j**: Maps dependencies between datasets, variables, and business rules. Supports an in-memory Graph fallback.
- **RDFLib**: Supports OWL classification parsing and semantic ontology queries (SPARQL).

---

## Dynamic LLM Routing (OpenAI & Gemini)

The system dynamically selects the LLM provider based on request payloads.
- **OpenAI Compatible Client**: Set the global `OPENAI_API_KEY` in environment config or send dynamically in header/arguments.
- **Gemini (Google AI) Client**: Set `GEMINI_API_KEY` in environment config or send dynamically.

Request example:
```json
{
  "query": "Generate complete DM pipeline",
  "llm_provider": "gemini",
  "llm_model": "gemini-1.5-pro",
  "api_key": "AIzaSy..."
}
```

---

## Folder Layout

- `app/`
  - `agents/`: Folders for each of the 10 agents, containing `prompts.py`, `agent.py`, `models.py`, `utils.py`, and `README.md`.
  - `api/`: FastAPI route configurations.
  - `config/`: App environments and dynamic constants.
  - `database/`: SQLAlchemy schemas for relational database storage.
  - `mcp/`: Standalone Model Context Protocol servers (STTM, SQL, Git, Lineage).
  - `services/`: Vector database, graph database, and ontology graph drivers.
  - `utils/`: Parser files for ingestion (XLSX, CSV, PDF, Docx).
- `tests/`: Integration and unit tests.
- `docker/`: Build layers.

---

## Installation & Running

### Option 1: Local Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy env template and set credentials:
   ```bash
   cp .env.example .env
   ```
3. Start the application server:
   ```bash
   python app/main.py
   ```
4. Access the API dashboard at `http://localhost:8000/docs`.

### Option 2: Docker Compose Setup
Run:
```bash
docker-compose up --build
```
This spawns the API server, Neo4j, and Qdrant in containerized pods.
