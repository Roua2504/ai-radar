# collect_huggingface.py - step 1.2: the AI models trending right now.
#
# Hugging Face (huggingface.co) is where people publish AI models, like GitHub
# for models. Its API is a web address that answers with data (JSON) instead
# of a web page. Open this in your browser to see it raw:
#   https://huggingface.co/api/models?sort=trendingScore&limit=5

import httpx

import db

URL = "https://huggingface.co/api/models"
HOW_MANY = 30
HEADERS = {"User-Agent": "ai-radar-learning-project"}  # polite: say who we are


def collect():
    response = httpx.get(
        URL,
        params={"sort": "trendingScore", "limit": HOW_MANY},
        headers=HEADERS,
        timeout=30,
    )
    response.raise_for_status()  # stop with a clear error if the site said no
    models = response.json()     # JSON text -> a Python list of dictionaries

    conn = db.connect()
    new = 0
    for model in models:
        name = model["id"]  # e.g. "Qwen/Qwen4-35B-A3B" = author/model
        task = model.get("pipeline_tag") or "unknown task"
        tags = ", ".join(model.get("tags", [])[:8])
        new += db.save_item(
            conn,
            item_id="hf:" + name,
            source="huggingface",
            title=name,
            url="https://huggingface.co/" + name,
            text=f"Task: {task}. Downloads: {model.get('downloads', 0)}. Tags: {tags}",
            published=model.get("createdAt"),
            popularity=model.get("likes", 0),
        )
    conn.commit()
    conn.close()
    print(f"Hugging Face: {new} new models saved (out of {len(models)} trending).")


if __name__ == "__main__":
    collect()
