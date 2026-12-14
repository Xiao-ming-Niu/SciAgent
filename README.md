# SciAgent

A scientific deep research and experiment agent, built from scratch as a learning project.

SciAgent turns a research question into a traceable workflow: plan the task, retrieve
literature evidence, design a numerical experiment, call validated scientific tools,
verify the result, and generate a report with citations.

> Status: S0 and S1 are complete. S2 (FastAPI backend and task API) is next.
> No benchmark numbers are claimed yet.

## Why this project

- Re-implement the agent loop, tool registry, and budget control without an agent framework.
- Build a research RAG pipeline with explicit evidence identifiers and citation checks.
- Compare a native orchestrator with a LangGraph workflow behind one interface.
- Validate numerical tools against analytic solutions and convergence orders.
- Evaluate retrieval and tool-calling behavior with a small, manually reviewed dataset.

## Architecture

```mermaid
flowchart TD
    API["FastAPI · REST / SSE"] --> SVC["TaskService"]
    SVC --> ORCH["Orchestrator"]
    ORCH --> NATIVE["Native orchestrator"]
    ORCH --> LG["LangGraph workflow"]
    NATIVE --> RT["Agent runtime"]
    LG --> RT
    RT --> MP["Model provider · DeepSeek / Mock"]
    RT --> REG["Tool registry"]
    RT --> RAG["Retrieval · dense / BM25 / hybrid"]
    RAG --> EVID["Evidence store"]
    RT --> TRACE["Trace and artifacts"]
```

## Roadmap

| Stage | Scope | Status |
|---|---|---|
| S0 | Project foundation, packaging, CI | Completed |
| S1 | Native agent loop, tool registry, providers | Completed |
| S2 | FastAPI backend and task API | Next |
| S3 | Basic RAG and embeddings | Planned |
| S4 | Agentic RAG, evidence, reranking | Planned |
| S5 | LangGraph workflow and recovery | Planned |
| S6 | Scientific computing tools | Planned |
| S7 | Evaluation harness and experiments | Planned |
| S8 | Deployment and public release | Planned |

## Quickstart

Python 3.11 or newer is required. This project uses `pyproject.toml` as the single
source of dependencies.

```bash
mamba create -n sciagent python=3.11
mamba activate sciagent
python -m pip install -e ".[dev]"
python scripts/check_env.py
python -m pytest -q
```

PyTorch for embeddings is optional and installed as the CPU build in v1:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[embeddings]"
```

A GPU build is not required. If later experiments need it, install from the
matching CUDA index (for example, `cu126`) instead of the CPU index.

DeepSeek API configuration:

```bash
cp .env.example .env
# edit .env and set SCIAGENT_DEEPSEEK_API_KEY
```

## Development

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

## Project layout

```text
src/sciagent/      application package
tests/             unit and integration tests
evaluation/        datasets, metrics, experiment runners
scripts/           developer utilities
docs/              architecture, decisions, learning notes
data/              local corpus manifest and ignored artifacts
```

## License

MIT. See `LICENSE`.
