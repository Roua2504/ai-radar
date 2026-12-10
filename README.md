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

## Phase 1: the first Radar

```
arXiv, Hugging Face, GitHub, Hacker News  ->  radar.db  ->  llama3.2 summary  ->  rating + score  ->  top 5 page
```

| File | What it does |
|---|---|
| `collect_*.py`, `collect_all.py` | Fetch new AI papers, models, projects and Show HN posts through free APIs |
| `db.py` | SQLite storage, with no duplicates and migrations that keep data |
| `summarise.py` | 2-sentence summaries with a system prompt + a few-shot example |
| `rank.py` | Structured JSON ratings (Pydantic schema) with a rubric, mixed with popularity and freshness |
| `cards.py` | Turns each item into a 3-second card: emoji, one simple line, kind, who it's for, "try it today" |
| `glossary.py` | Hand-written simple meanings of AI words (never invented by the model) |
| `screenshots.py` | Finds a real picture and demo video for each item (README screenshots, uploaded videos, YouTube, paper figures, site previews) and checks each video link really is a video |
| `app.py` | Streamlit page: ⚡ Quick rate (one card at a time), 🏆 Top 5, 📋 All; 👍/👎 = training data for Phase 2 |
| `morning.py`, `schedule_morning.ps1` | Runs everything every weekday morning with Windows Task Scheduler |

### What I learned
- Small models copy the **shape** of instructions ("Here are 2 sentences: 1. ..."): a few-shot example fixed it, but examples also pass on their own habits.
- LLM judges without a rubric give everything the same score; with a rubric the scores spread out, but they cluster on a few values.
- Errors travel downstream: a hallucinated summary ("MCP = Mesh Compression Protocol") led to a wrong rating.

## Run it
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install ollama arxiv httpx pydantic streamlit
ollama pull llama3.2
python morning.py          # collect, summarise, rank
streamlit run app.py       # open http://localhost:8501
```
