# collect_hackernews.py - step 1.2: AI things people built and showed this week.
#
# Hacker News is a forum where engineers share projects. "Show HN" posts are
# people presenting something they made: perfect for "Best of AI" later.
# We use the free search API run by Algolia.

import time
from datetime import datetime, timezone

import httpx

import db

URL = "https://hn.algolia.com/api/v1/search"
SEARCHES = ["AI", "LLM", "agent"]
DAYS_BACK = 7
MIN_POINTS = 10  # skip posts nobody upvoted
HEADERS = {"User-Agent": "ai-radar-learning-project"}


def collect():
    since = int(time.time()) - DAYS_BACK * 24 * 3600  # a date as seconds since 1970
    conn = db.connect()
    new = checked = 0

    for words in SEARCHES:
        response = httpx.get(
            URL,
            params={
                "tags": "show_hn",
                "query": words,
                "numericFilters": f"created_at_i>{since},points>={MIN_POINTS}",
                "hitsPerPage": 20,
            },
            headers=HEADERS,
            timeout=30,
        )
        response.raise_for_status()
        for post in response.json()["hits"]:
            checked += 1
            discussion = f"https://news.ycombinator.com/item?id={post['objectID']}"
            new += db.save_item(
                conn,
                item_id="hn:" + post["objectID"],
                source="hackernews",
                title=post["title"].removeprefix("Show HN:").strip(),
                url=post.get("url") or discussion,  # some posts have no link
                text=f"Discussion: {discussion}",
                published=datetime.fromtimestamp(post["created_at_i"], timezone.utc).isoformat(),
                popularity=post["points"],
            )
    conn.commit()
    conn.close()
    print(f"Hacker News: {new} new posts saved (out of {checked} checked).")


if __name__ == "__main__":
    collect()
