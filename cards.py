# cards.py - turn each item into a short, visual card you understand in 3 seconds.
#
# For every item, the model writes (in JSON):
#   emoji      one picture for it           🎨
#   one_liner  what it is, max 12 words     "Talk to an AI inside Blender to build 3D objects"
#   kind       Tool / Model / Research / Demo / Learning / Other
#   who_for    2-4 words                    "3D artists"
#   can_try    can you try or use it today?
#   example    "Imagine you type ... and get ..."  (so you can picture it)
#
# Hard words are explained by glossary.py (written by hand, never invented).
#
#   python cards.py        -> make cards for every item still missing one
#   python cards.py 5      -> only 5 (quick test)

import sys
from typing import Literal

import ollama
from pydantic import BaseModel, Field

import db

MODEL = "llama3.2"

SYSTEM_PROMPT = """You turn AI news into a tiny card that a busy person understands in 3 seconds.
Use only facts from the text. Simple everyday words, no jargon, no names of techniques.
one_liner: what it does for a person, maximum 12 words, starts with a verb or "A/An".
kind: Tool (an app or library you use), Model (an AI model you download),
Research (a paper), Demo (something built to show off), Learning (to study from), or Other.
who_for: 2 to 4 words.
can_try: true if there is something to use or download now (tool, model, demo, code).
example: ONE sentence starting with "Imagine", maximum 25 words, showing a concrete everyday
moment where someone uses it (what they type or do, and what they get back).
Do not add features that are not in the text."""


class Card(BaseModel):
    emoji: str = Field(max_length=4)
    one_liner: str
    kind: Literal["Tool", "Model", "Research", "Demo", "Learning", "Other"]
    who_for: str
    can_try: bool
    example: str  # "Imagine..." a concrete situation, so you can picture it


# Few-shot: two examples of perfect cards (a paper and a tool), to copy the style.
EXAMPLES = [
    ("Source: arxiv\nTitle: Faster Attention with Sparse Windows\n"
     "Summary: The paper proposes a sparse attention method that makes long-text models 3x faster.",
     Card(emoji="⚡", one_liner="A trick that makes AI read long texts 3x faster",
          kind="Research", who_for="AI researchers", can_try=False,
          example="Imagine pasting a whole book into a chatbot and getting the answer in "
                  "10 seconds instead of 30.")),
    ("Source: github\nTitle: acme/pdf-chat\n"
     "Summary: pdf-chat lets you ask questions about your PDF files with a local model.",
     Card(emoji="📑", one_liner="Ask questions to your PDF files, offline",
          kind="Tool", who_for="Anyone with documents", can_try=True,
          example="Imagine asking your 80-page contract 'when does it end?' and getting the "
                  "answer, without the file leaving your PC.")),
]


def make_card(item):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for question, answer in EXAMPLES:
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": answer.model_dump_json()})
    messages.append({
        "role": "user",
        "content": f"Source: {item['source']}\nTitle: {item['title']}\nSummary: {item['ai_summary']}",
    })
    response = ollama.chat(
        model=MODEL,
        messages=messages,
        format=Card.model_json_schema(),  # structured output, like rank.py
        options={"temperature": 0.2},
    )
    return Card.model_validate_json(response["message"]["content"])


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else -1
    conn = db.connect()
    items = conn.execute(
        "SELECT * FROM items WHERE example IS NULL AND ai_summary IS NOT NULL "
        "ORDER BY score DESC LIMIT ?",
        (limit,),
    ).fetchall()
    print(f"Making {len(items)} cards...")
    for number, item in enumerate(items, start=1):
        try:
            card = make_card(item)
        except Exception as error:  # a rare badly formed answer: skip it, try again next run
            print(f"  [{number}] skipped: {error}")
            continue
        conn.execute(
            "UPDATE items SET emoji=?, one_liner=?, kind=?, who_for=?, can_try=?, example=? "
            "WHERE id=?",
            (card.emoji, card.one_liner, card.kind, card.who_for, int(card.can_try),
             card.example, item["id"]),
        )
        conn.commit()
        print(f"  [{number}/{len(items)}] {card.emoji} {card.one_liner}\n      {card.example}")
    conn.close()


if __name__ == "__main__":
    main()
