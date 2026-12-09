# collect_all.py - run every collector, one after the other.
# This is the one command you run each morning: python collect_all.py

import collect_arxiv
import collect_github
import collect_hackernews
import collect_huggingface
import db

COLLECTORS = [collect_arxiv, collect_huggingface, collect_github, collect_hackernews]

for collector in COLLECTORS:
    try:
        collector.collect()
    except Exception as error:
        # One source failing (site down, no internet) must not stop the others.
        print(f"{collector.__name__} failed: {error}")

# Show how many items each source has in total.
conn = db.connect()
print("\nIn the database:")
for row in conn.execute("SELECT source, COUNT(*) AS n FROM items GROUP BY source"):
    print(f"  {row['source']:<12} {row['n']}")
conn.close()
