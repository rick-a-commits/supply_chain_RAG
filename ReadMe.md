# Supply Chain Document Assistant

A Streamlit RAG assistant for querying internal transport carrier and warehouse contracts, built on Azure AI Foundry.

## Overview

Contract lookup at most companies means asking someone who's been there a while, digging through a shared drive, or opening PDFs one at a time. This app puts a chat interface in front of the contract corpus so questions like *"which carrier contracts are still valid?"* or *"what are the notice periods for our warehouse leases?"* get answered in a few seconds.

Built as a hands-on project for the Microsoft AI-103 certification (Azure AI Apps and Agents Developer Associate), so the architecture is intentionally Foundry-native rather than a generic RAG stack.

## Architecture

- **Frontend:** Streamlit chat UI with per-session conversation history
- **LLM + Retrieval:** Azure AI Foundry via the OpenAI SDK (Responses API)
- **Vector stores:** Two Foundry-managed vector stores — one for carrier contracts (~15 PDFs), one for warehouse contracts (~6 PDFs)
- **Tools:** Built-in `file_search` for the contracts, `web_search` as a fallback for questions beyond the corpus
- **Auth:** Microsoft Entra ID via `DefaultAzureCredential` — no static API keys

Conversation continuity is handled server-side using the Responses API's `previous_response_id`, so history isn't rebuilt from scratch on every turn.

## Prerequisites

- Python 3.11 or newer
- An Azure subscription with an Azure AI Foundry resource
- A deployed chat model (tested with `gpt-4o`) in that resource
- The **Cognitive Services OpenAI User** role assigned to your identity on the Foundry resource (Owner alone is not enough — data plane access is a separate role)
- Azure CLI installed and logged in (`az login`)

## Setup

```bash
git clone <your-repo-url>
cd supply_chain_rag

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

pip install -r requirements.txt

az login
```

## Environment Variables

Create a `.env` file in the project root:

```
AZURE_PROJECT_ENDPOINT=https://<your-resource>.openai.azure.com/openai/v1/
MODEL_DEPLOYMENT_NAME=<your-deployment-name>
vs_carriers_id=vs_<from_notebook>
vs_warehouses_id=vs_<from_notebook>
```

Notes:
- The `/openai/v1/` suffix on the endpoint is required — the SDK constructs URLs by appending to `base_url`.
- Vector store IDs come from the notebook (see Usage). Never commit `.env`.

## Usage

**First-time setup** — run the notebook once to create the vector stores and upload the PDFs:

1. Place your carrier PDFs in `./carriers/` and warehouse PDFs in `./warehouse/`
2. Open `vector_stores.ipynb` and run all cells
3. Copy the printed vector store IDs into your `.env` as `vs_carriers_id` and `vs_warehouses_id`

**Running the app:**

```bash
streamlit run chat-app.py
```

The app opens at `http://localhost:8501`. Type a question — the assistant searches the contracts first and falls back to web search for anything outside the corpus.

## Project Structure

```
supply_chain_rag/
├── chat-app.py           # Streamlit chat interface
├── vector_stores.ipynb   # One-time setup: creates vector stores, uploads PDFs
├── carriers/             # Carrier contract PDFs (input)
├── warehouse/            # Warehouse contract PDFs (input)
├── requirements.txt      # Python dependencies
├── .env                  # Not committed — API endpoint, model, vector store IDs
└── README.md
```

## Known Limitations

Being upfront so future-me and anyone reviewing this knows the sharp edges:

- **Date reasoning:** The model occasionally miscategorizes contracts as still valid when they've recently expired (e.g. an end date one month in the past may still get called "valid"). Mitigated with explicit instructions about handling missing/past end dates, but not fully solved. A more robust fix — extracting `end_date` in Python at ingestion time and storing it in a structured index alongside the vector store — is on the roadmap.
- **Web search leaks queries outside Azure's compliance boundary.** Fine for a personal learning project; not suitable as-is for a real corporate contract corpus. Would need to be removed or replaced with a Microsoft-internal search connector for that use case.
- **Session state is per-browser-session and lost on app restart.** No persistent history.
- **The vector stores are shared across all users;** only the conversation history is per-session.
- **Regex/heuristic-free retrieval.** All ranking is Foundry's default hybrid search — no custom reranking or filter metadata.

## Roadmap

Ordered by expected impact on answer quality:

1. **Ingestion-time metadata extraction** — parse `contract_id`, `counterparty`, `start_date`, `end_date`, `contract_type` at upload time; store in SQLite alongside the vector store. Query flow becomes: vector search finds candidate contracts → SQL filters/sorts by structured fields → LLM formats the answer. Eliminates date-arithmetic errors.
2. **Citation display** — surface source filenames and page numbers in the UI so users can verify claims against the original PDF.
3. **Incremental ingestion** — add new contracts to existing vector stores without recreating them.
4. **Evaluation harness** — a known-answer test set (~15-20 questions) run with Foundry's evaluation tools to catch regressions when instructions or models change.

## Tech Notes

- Uses the newer OpenAI SDK pattern with `base_url` ending in `/openai/v1/` and `api_key=token_provider` for Entra ID auth. This is Foundry's unified inference path — different from the classic `AzureOpenAI` client + `api_version` pattern seen in older tutorials.
- `client.vector_stores.search()` (the standalone search endpoint) is not currently supported on Azure OpenAI as of this writing — vector stores must be queried via the `file_search` tool inside `responses.create()`. Documented here in case anyone else hits it.

## License

MIT