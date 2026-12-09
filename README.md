# AI Radar

A personal app that keeps me up to date with AI: every day it collects new papers, models, tools and the best things people built with AI, then explains them with a local model.

Built while learning LLMs, agents, local models and deep learning. Everything runs locally and costs $0.

## Phase 0: setup and first experiments

| File | What it does |
|---|---|
| `hello.py` | Python asks the local model (llama3.2 via Ollama) a question |
| `measure.py` | Measures tokens in/out and generation speed |
| `compare.py` | Compares a 1B and a 3B model on speed and answer quality |

### What I measured
- llama3.2 (3B) writes about **36 tokens/s** on my laptop; the 1B model about **77 tokens/s**.
- The first request is slow (model loading from disk); later ones are fast.
- The 1B model failed a reasoning question and **hallucinated** a claim in a summary; the 3B model got both right.
- Decision: use the 3B model for summaries, because accuracy matters more than speed.

## Run it
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install ollama
ollama pull llama3.2
python hello.py
```
