# rank.py - step 1.4: pick YOUR top 5 for today.
#
# Two parts:
#   A. The model RATES each item (is it really AI? how interesting for you?)
#      and answers in strict JSON, so Python can read it reliably.
#   B. A formula mixes that rating with popularity and freshness into one score.
#
#   python rank.py        -> rate new items, then show the top 5
#   python rank.py 5      -> rate only 5 new items (quick test)

import math
import sys
from datetime import datetime, timezone

import ollama
from pydantic import BaseModel, Field

import db

MODEL = "llama3.2"

# Edit this to change what the Radar looks for.
MY_INTERESTS = """LLM agents and tool use, local and open-source models,
deep learning explained from scratch, creative or surprising things people built with AI"""

# A RUBRIC: what each score means, with examples. Without it, models give
# almost everything the same "safe" score (we saw 8/10 for everything).
SYSTEM_PROMPT = f"""You rate AI news for one engineer. Their interests: {MY_INTERESTS}.
Judge only from the title and summary you are given.

is_ai: true only if the item is really about artificial intelligence or machine learning.
A fast PDF viewer or a database tool is NOT AI, even if posted on an AI forum.

interest (be strict, use the whole scale, most items are 3 to 6):
9-10 = rare. A new open model they can run locally, or a tool for building agents they can try today.
7-8  = clearly about their interests and practical.
4-6  = solid AI work, but narrow, very academic, or outside their interests.
1-3  = weak link to their interests, or too vague to be useful.
0    = not AI.

reason: one short sentence explaining the rating."""


# A. STRUCTURED OUTPUT: describe the exact shape of the answer we want.
# Pydantic turns this class into a JSON schema; Ollama forces the model to follow it.
class Rating(BaseModel):
    is_ai: bool
    interest: int = Field(ge=0, le=10)  # ge/le = must be between 0 and 10
    reason: str


def rate(item):
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Title: {item['title']}\nSummary: {item['ai_summary']}"},
        ],
        format=Rating.model_json_schema(),  # <- the answer MUST match this shape
        options={"temperature": 0},
    )
    # The answer is JSON text like {"is_ai": true, "interest": 8, "reason": "..."}
    # model_validate_json reads it and checks every field (and the 0-10 range).
    return Rating.model_validate_json(response["message"]["content"])


# B. THE SCORE: three signals, each between 0 and 1, mixed with weights.
WEIGHT_INTEREST = 0.6    # what the model thinks of it for you
WEIGHT_POPULARITY = 0.3  # what other people think (stars, likes, points)
WEIGHT_FRESHNESS = 0.1   # newer is better


def popularity_signal(item, max_by_source):
    # Papers have no likes: give them a neutral middle value.
    if item["popularity"] is None:
        return 0.5
    # Compare within the same source (GitHub stars and HN points use different scales).
    # log() so that 10,000 likes isn't 100x better than 100 likes, just better.
    return math.log1p(item["popularity"]) / math.log1p(max_by_source[item["source"]])


def freshness_signal(item):
    if not item["published"]:
        return 0.5
    published = datetime.fromisoformat(item["published"].replace("Z", "+00:00"))
    days_old = (datetime.now(timezone.utc) - published).days
    return max(0.0, 1 - days_old / 14)  # today = 1, two weeks old or more = 0


def compute_scores(conn):
    max_by_source = {
        row["source"]: row["top"] or 1
        for row in conn.execute("SELECT source, MAX(popularity) AS top FROM items GROUP BY source")
    }
    for item in conn.execute("SELECT * FROM items WHERE interest IS NOT NULL").fetchall():
        if not item["is_ai"]:
            score = 0.0  # not AI = never in the top 5
        else:
            score = (WEIGHT_INTEREST * item["interest"] / 10
                     + WEIGHT_POPULARITY * popularity_signal(item, max_by_source)
                     + WEIGHT_FRESHNESS * freshness_signal(item))
        conn.execute("UPDATE items SET score = ? WHERE id = ?", (round(score, 3), item["id"]))
    conn.commit()


def top_five(conn):
    # Best scores first, but at most 2 per source, so you get a mix.
    picked, per_source = [], {}
    # fetchall() closes the read at once (stopping after 5 would leave it open and lock writes).
    for item in conn.execute("SELECT * FROM items WHERE score > 0 ORDER BY score DESC").fetchall():
        if per_source.get(item["source"], 0) < 2:
            picked.append(item)
            per_source[item["source"]] = per_source.get(item["source"], 0) + 1
        if len(picked) == 5:
            break
    return picked


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else -1
    conn = db.connect()

    to_rate = conn.execute(
        "SELECT * FROM items WHERE interest IS NULL AND ai_summary IS NOT NULL LIMIT ?", (limit,)
    ).fetchall()
    print(f"Rating {len(to_rate)} items...")
    for number, item in enumerate(to_rate, start=1):
        rating = rate(item)
        conn.execute(
            "UPDATE items SET is_ai = ?, interest = ?, reason = ? WHERE id = ?",
            (int(rating.is_ai), rating.interest, rating.reason, item["id"]),
        )
        conn.commit()
        flag = "AI " if rating.is_ai else "---"
        print(f"  [{number}/{len(to_rate)}] {flag} {rating.interest:>2}/10  {item['title'][:55]}")

    compute_scores(conn)

    print("\n=== YOUR TOP 5 TODAY ===")
    for rank, item in enumerate(top_five(conn), start=1):
        print(f"\n{rank}. [{item['source']}] {item['title']}   (score {item['score']:.2f})")
        print(f"   {item['ai_summary']}")
        print(f"   Why: {item['reason']}")
        print(f"   {item['url']}")
    conn.close()


if __name__ == "__main__":
    main()
