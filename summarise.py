# summarise.py - step 1.3: the local model writes a short, clear summary of each item.
#
# It reads every item that has no summary yet, asks llama3.2 to explain it,
# and saves the answer in the "ai_summary" column.
#
#   python summarise.py          -> summarise everything still missing
#   python summarise.py 5        -> only 5 items (to test quickly)

import sys
import time

import ollama

import db

MODEL = "llama3.2"

# The SYSTEM prompt = the model's job description. It applies to every question.
# Rules are specific on purpose: small models need clear instructions (Step 6!).
SYSTEM_PROMPT = """You explain AI news to an engineer who is learning AI.
Reply with exactly 2 short sentences in plain English and nothing else:
the first says what it is, the second says why it matters or who it helps.
No introduction, no numbering, no labels.
Use ONLY facts from the text you are given. Never invent numbers or claims.
If the text is too thin to know what it is, reply only: Not enough information."""

# FEW-SHOT: one example question with a perfect answer. Small models copy
# the shape of an example much better than they follow written rules.
EXAMPLE_QUESTION = """Source: huggingface
Title: acme/TinyCoder-1B
Text: Task: text-generation. Downloads: 52000. Tags: code, llama, gguf, license:mit"""
EXAMPLE_ANSWER = (
    "TinyCoder-1B is an open text-generation model for writing code, released under the MIT licence. "
    "It helps developers who want a free coding model they can use and modify."
)

MAX_INPUT_CHARS = 1500  # long abstracts are cut: reading is cheap, but not free


def summarise(item):
    # The USER prompt = this specific item.
    user_prompt = (
        f"Source: {item['source']}\n"
        f"Title: {item['title']}\n"
        f"Text: {(item['text'] or '')[:MAX_INPUT_CHARS]}"
    )
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": EXAMPLE_QUESTION},      # the example...
            {"role": "assistant", "content": EXAMPLE_ANSWER},   # ...and its perfect answer
            {"role": "user", "content": user_prompt},           # now the real item
        ],
        options={
            "temperature": 0.2,  # a little freedom in wording, but mostly factual
            "num_predict": 120,  # hard limit on answer length (tokens): keeps it fast
        },
    )
    return response["message"]["content"].strip()


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else -1  # -1 = no limit in SQLite

    conn = db.connect()
    items = conn.execute(
        "SELECT * FROM items WHERE ai_summary IS NULL ORDER BY collected_at LIMIT ?",
        (limit,),
    ).fetchall()
    print(f"{len(items)} items to summarise with {MODEL}...\n")

    start = time.time()
    for number, item in enumerate(items, start=1):
        summary = summarise(item)
        conn.execute("UPDATE items SET ai_summary = ? WHERE id = ?", (summary, item["id"]))
        conn.commit()  # save after each one: if you stop it, nothing is lost
        print(f"[{number}/{len(items)}] {item['source']}: {item['title'][:60]}")
        print(f"    {summary}\n")

    minutes = (time.time() - start) / 60
    print(f"Done: {len(items)} summaries in {minutes:.1f} minutes.")
    conn.close()


if __name__ == "__main__":
    main()
