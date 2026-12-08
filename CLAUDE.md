# CLAUDE.md

Read `AGENTS.md` first. It is the project contract.

## Local environment

- Conda env: `ai-app`, Python 3.11.
- Interpreter: `E:/Miniforge3/envs/ai-app/python.exe`.
- The shell default `python` is a different installation; do not use it.
- Install: `python -m pip install -e ".[dev]"`.
- PyTorch: CPU build; GPU is optional and not required for v1.
- Quality gates: `python -m ruff check .`, `python -m ruff format --check .`, `python -m pytest -q`.

## Working agreement

- S0 is executed by the assistant; from S1, core mechanisms are implemented by the learner.
- In LEARN mode, explain, give hints, TODOs, and debugging clues; do not write the learner's core implementation.
- Never commit secrets, PDFs, or `data/artifacts/`.
