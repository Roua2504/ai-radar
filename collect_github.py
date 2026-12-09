# collect_github.py - step 1.2: new AI projects people are starring this week.
#
# GitHub's search API finds repositories (projects) by topic and creation date.
# Without signing in, GitHub allows 10 searches per minute: we use 3.

from datetime import date, timedelta

import httpx

import db

URL = "https://api.github.com/search/repositories"
TOPICS = ["llm", "ai-agents", "generative-ai"]
PER_TOPIC = 10
DAYS_BACK = 7
HEADERS = {"User-Agent": "ai-radar-learning-project"}


def collect():
    since = (date.today() - timedelta(days=DAYS_BACK)).isoformat()
    conn = db.connect()
    new = checked = 0

    for topic in TOPICS:
        # "created:>2026-12-02" = only projects created after that date.
        # sort by stars = the ones people liked most come first.
        response = httpx.get(
            URL,
            params={"q": f"topic:{topic} created:>{since}", "sort": "stars",
                    "order": "desc", "per_page": PER_TOPIC},
            headers=HEADERS,
            timeout=30,
        )
        response.raise_for_status()
        for repo in response.json()["items"]:
            checked += 1
            new += db.save_item(
                conn,
                item_id="github:" + repo["full_name"],
                source="github",
                title=repo["full_name"],
                url=repo["html_url"],
                text=repo["description"] or "",
                published=repo["created_at"],
                popularity=repo["stargazers_count"],
            )
    conn.commit()
    conn.close()
    print(f"GitHub: {new} new projects saved (out of {checked} checked).")


if __name__ == "__main__":
    collect()
