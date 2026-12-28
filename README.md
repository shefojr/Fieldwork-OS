# Fieldwork OS

A local research workspace styled as a 1990s public library. Enter a question, review the sources behind each claim and download a cited brief. Previously saved sessions reopen without repeating a web search.

## Live benchmark

In a ten-question run, Fieldwork collected 116 source entries and produced 95 claims. Median research time was 37.85 seconds, excluding report generation. [Review the full benchmark](BENCHMARK.md) for per-question results and limitations.

## Architecture

```mermaid
flowchart TD
    UI[Streamlit desk] --> API[FastAPI live analysis]
    API --> P[Planner] --> R[Tavily research] --> A[Analysis] --> V[Verification]
    V --> C{Coverage gaps and retry available?}
    C -->|Yes| F[Targeted search, analysis and verification]
    F --> C
    C -->|No| D[Conflict detection]
    D --> UI
    UI --> W[Writer on demand]
    W --> EX[TXT and PDF]
    UI <--> DB[(Local SQLite history)]
```

LangGraph coordinates the research pipeline. The writer runs separately when the user requests a report. Pydantic validates structured outputs. The coverage heuristic can request one follow-up pass. It may miss relevant passages. The model's support counts measure agreement with supplied excerpts. Check the original publications before relying on the report.

## Windows quick start

Use Python 3.12 and a running Ollama installation with the model named in your configuration. From the project root in PowerShell, create a virtual environment for a fresh checkout only.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install langgraph==1.3.6 reportlab==4.4.10
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Configure OLLAMA_BASE_URL, OLLAMA_MODEL and TAVILY_API_KEY locally. The model must be installed in Ollama. Review start.bat for local absolute paths before moving the project. Run `.\start.bat` and open http://127.0.0.1:8501. The FastAPI health endpoint is http://127.0.0.1:8000/health. Keep both processes running.

## Research history

Open Research → Research history. Search by a word in the question, select Open and switch to Results or Analysis. Opening a record replaces the current draft. Generating a report again replaces that record's saved report. Identical analysis payloads share a record. A new run with different timings will normally create a new record.

New completed dashboard analyses save locally, including original excerpts, URLs and verdicts. Generated TXT and PDF content is stored with the analysis. The history button creates a checked snapshot under `%USERPROFILE%\.fieldwork_os\backups`. Copy the snapshot to a private external drive for protection against disk failure. To restore, close both servers, copy the current database to a safe location, and place the snapshot at `%USERPROFILE%\.fieldwork_os\research.sqlite3`. Existing PDF files cannot reconstruct missing pipeline data.

## Testing

```powershell
.\.venv\Scripts\python.exe -m evaluations.fieldwork_checks
.\.venv\Scripts\python.exe -m evaluations.fieldwork_benchmark --live --count 1
```

Offline regression tests use temporary storage. The second command uses real search credits. Set count to 10 for the full suite. Results go to outputs as JSON Lines. Inspect errors, median runtime, follow-up frequency and individual stage timings. Rate evidence quality manually on a held-out set before quoting accuracy. Compare repeated trials using the same configuration, queries and model.

## Privacy

- Keep this single-user dashboard on localhost. Anyone with dashboard access can open saved history. SQLite and its backups are unencrypted.
- Web searches send queries to Tavily. Local model inference still depends on the configured Ollama endpoint.
