# app.py - step 1.5: your Radar as a web page.
#
# Streamlit turns this Python file into a page in your browser.
# Every time you click something, Streamlit re-runs this file from top to bottom.
#
#   streamlit run app.py      -> opens http://localhost:8501

import streamlit as st

import db
import rank

SOURCE_ICONS = {"arxiv": "📄", "huggingface": "🤗", "github": "💻", "hackernews": "🔶"}
SOURCE_NAMES = {"arxiv": "arXiv paper", "huggingface": "Hugging Face model",
                "github": "GitHub project", "hackernews": "Hacker News"}

st.set_page_config(page_title="AI Radar", page_icon="📡", layout="centered")


def save_feedback(item_id, value):
    # Your 👍 / 👎 is saved in the database. In Phase 2, your own model learns from it.
    conn = db.connect()
    conn.execute("UPDATE items SET feedback = ? WHERE id = ?", (value, item_id))
    conn.commit()
    conn.close()


def show_card(item, key_prefix):
    # One item = one bordered box.
    with st.container(border=True):
        icon = SOURCE_ICONS.get(item["source"], "•")
        st.caption(f"{icon} {SOURCE_NAMES.get(item['source'], item['source'])}"
                   f"  ·  score {item['score']:.2f}  ·  interest {item['interest']}/10")
        st.markdown(f"**[{item['title']}]({item['url']})**")
        st.write(item["ai_summary"])
        st.caption(f"Why: {item['reason']}")

        like, dislike, status = st.columns([1, 1, 4])
        if like.button("👍", key=f"{key_prefix}-up-{item['id']}"):
            save_feedback(item["id"], 1)
            st.rerun()  # redraw the page so the new state shows
        if dislike.button("👎", key=f"{key_prefix}-down-{item['id']}"):
            save_feedback(item["id"], -1)
            st.rerun()
        if item["feedback"] == 1:
            status.success("You liked this")
        elif item["feedback"] == -1:
            status.error("Not for you")


conn = db.connect()

st.title("📡 AI Radar")
total = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
rated = conn.execute("SELECT COUNT(*) FROM items WHERE feedback IS NOT NULL").fetchone()[0]
st.caption(f"{total} items collected  ·  you rated {rated} of them (Phase 2 needs about 100)")

# --- Part 1: today's top 5 ---
st.header("Your top 5 today")
top = rank.top_five(conn)
if not top:
    st.info("Nothing ranked yet. Run: python collect_all.py, python summarise.py, python rank.py")
for item in top:
    show_card(item, "top")

# --- Part 2: everything else, with a filter by source ---
st.header("Everything else")
choice = st.radio("Source", ["all"] + list(SOURCE_ICONS), horizontal=True,
                  format_func=lambda s: "All" if s == "all" else f"{SOURCE_ICONS[s]} {s}")
query = "SELECT * FROM items WHERE score > 0"
params = []
if choice != "all":
    query += " AND source = ?"
    params.append(choice)
query += " ORDER BY score DESC LIMIT 30"

top_ids = {item["id"] for item in top}
for item in conn.execute(query, params):
    if item["id"] not in top_ids:  # don't repeat the top 5
        show_card(item, "all")

conn.close()
