# app.py - your Radar as a web page, made to be understood in seconds.
#
# Streamlit turns this Python file into a page in your browser.
# Every click re-runs this file from top to bottom.
#
#   streamlit run app.py      -> opens http://localhost:8501
#
# 3 tabs:
#   ⚡ Quick rate : one big card at a time, like / skip / not for me
#   🏆 Top 5      : today's best picks
#   📋 All        : everything, filtered by kind

import streamlit as st

import db
import glossary
import rank

GOAL = 100  # Phase 2 needs about 100 ratings
KIND_ICONS = {"Tool": "🧰", "Model": "🧠", "Research": "📄", "Demo": "🎬", "Learning": "📚", "Other": "✨"}
SOURCE_NAMES = {"arxiv": "arXiv", "huggingface": "Hugging Face",
                "github": "GitHub", "hackernews": "Hacker News"}

st.set_page_config(page_title="AI Radar", page_icon="📡", layout="centered")

# Small CSS for the coloured labels ("chips") and the big text.
st.markdown(
    """
    <style>
    .chip {display:inline-block; padding:3px 12px; margin:0 6px 6px 0; border-radius:14px;
           font-size:0.85rem; background:rgba(127,127,127,0.18);}
    .chip.kind {background:rgba(83,74,183,0.28);}
    .chip.try  {background:rgba(127,127,127,0.10); border:1px solid rgba(127,127,127,0.35);}
    .big-emoji {font-size:3rem; line-height:1.1;}
    .one-liner {font-size:1.45rem; font-weight:600; line-height:1.35; margin:0.3rem 0 0.7rem;}
    .small-liner {font-size:1.1rem; font-weight:600; line-height:1.35;}
    .box {border-radius:8px; padding:10px 14px; margin:8px 0; line-height:1.55;}
    .box.example {background:rgba(83,74,183,0.22);}
    .box.words {background:rgba(127,127,127,0.13); font-size:0.95rem;}
    .question {text-align:center; font-size:1.1rem; font-weight:600; margin:14px 0 6px;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- helpers ----------

def save_feedback(item_id, value):
    conn = db.connect()
    conn.execute("UPDATE items SET feedback = ? WHERE id = ?", (value, item_id))
    conn.commit()
    conn.close()
    # Remember a message to show after the page redraws (st.rerun clears the screen).
    st.session_state.saved_message = "Saved: 👍 Yes" if value == 1 else "Saved: 👎 No"


def how_to_try(item):
    # HOW you can use it, decided by simple rules (no AI needed: the source and
    # the link already tell us, and rules never guess wrong).
    # Returns (label shown on the card, text of the button).
    link_is_code = "github.com" in (item["url"] or "")
    if item["source"] == "arxiv":
        return "📖 Read it: a research paper (PDF)", "Read the paper ↗"
    if item["source"] == "huggingface":
        return "🟡 Download the AI model: needs setup", "See the model ↗"
    if item["source"] == "github" or link_is_code:
        return "🔴 Code for programmers: download and run it", "See the code ↗"
    return "🟢 Just open the website and use it", "Open the website ↗"


def chips(item):
    # The 3 labels: what kind of thing, who it's for, and how you can try it.
    kind = item["kind"] or "Other"
    html = f'<span class="chip kind">{KIND_ICONS.get(kind, "✨")} {kind}</span>'
    if item["who_for"]:
        html += f'<span class="chip">👤 {item["who_for"]}</span>'
    label, _ = how_to_try(item)
    html += f'<span class="chip try">{label}</span>'
    return html


LEGEND = ("🟢 open and use · 🟡 needs setup · 🔴 for programmers · 📖 to read")


def explain_boxes(item):
    # 💡 an everyday example (from the model) + 📖 hard words (from glossary.py, by hand).
    html = ""
    if item["example"]:
        html += f'<div class="box example">💡 {item["example"]}</div>'
    words = glossary.find_words(item["title"], item["text"], item["ai_summary"])
    if words:
        lines = "<br>".join(f"📖 <b>{word}</b>: {meaning}" for word, meaning in words)
        html += f'<div class="box words">{lines}</div>'
    return html


def preview_image(item):
    # 1st choice: the real picture screenshots.py found on the item's own page.
    if item["image_url"]:
        return item["image_url"]
    # 2nd choice: GitHub makes a simple preview card for every project.
    if item["source"] == "github":
        return f"https://opengraph.githubassets.com/1/{item['title']}"
    return None


def picture_html(url, max_height):
    # The browser loads the picture itself (st.image would download it on the
    # server first, which can hang on a company network).
    return (f'<img src="{url}" style="width:100%;max-height:{max_height}px;object-fit:contain;'
            f'border-radius:8px;background:rgba(127,127,127,0.08);margin:4px 0 8px;">')


def show_media(place, item, max_height, autoplay):
    # Video first (seeing it move is the clearest), otherwise the picture.
    video = item["video_url"]
    if video and video.startswith("youtube:"):
        # youtube-nocookie = YouTube's privacy mode: no tracking cookies until you press play
        place.video(f"https://www.youtube-nocookie.com/embed/{video.removeprefix('youtube:')}")
    elif video:
        play = "autoplay muted loop" if autoplay else 'preload="metadata"'
        cover = f'poster="{item["image_url"]}"' if item["image_url"] else ""  # picture before ▶
        place.markdown(
            f'<video src="{video}" {play} {cover} controls playsinline style="width:100%;'
            f'max-height:{max_height}px;border-radius:8px;background:#000;margin:4px 0 8px;"></video>',
            unsafe_allow_html=True)
    else:
        image = preview_image(item)
        if image:
            place.markdown(picture_html(image, max_height), unsafe_allow_html=True)


def details(item):
    # Everything long stays hidden until you open "More".
    with st.expander("More details"):
        st.write(item["ai_summary"])
        st.caption(f"Why it was picked: {item['reason']}")
        st.caption(f"{SOURCE_NAMES.get(item['source'], item['source'])} · {item['title']} · "
                   f"score {item['score']:.2f}")


def small_card(item, key_prefix):
    with st.container(border=True):
        left, right = st.columns([1, 9])
        left.markdown(f'<div class="big-emoji">{item["emoji"] or "📡"}</div>', unsafe_allow_html=True)
        right.markdown(f'<div class="small-liner">{item["one_liner"] or item["title"]}</div>',
                       unsafe_allow_html=True)
        right.markdown(chips(item), unsafe_allow_html=True)
        show_media(right, item, 260, autoplay=False)  # in lists, videos wait for your click
        right.markdown(explain_boxes(item), unsafe_allow_html=True)
        like, dislike, open_it = right.columns([2, 2, 3])
        # The button you chose lights up (type="primary"), so you SEE your choice.
        liked, disliked = item["feedback"] == 1, item["feedback"] == -1
        if like.button("👍 Yes" + (" ✓" if liked else ""), key=f"{key_prefix}-up-{item['id']}",
                       type="primary" if liked else "secondary", width="stretch"):
            save_feedback(item["id"], 1)
            st.rerun()
        if dislike.button("👎 No" + (" ✓" if disliked else ""), key=f"{key_prefix}-down-{item['id']}",
                          type="primary" if disliked else "secondary", width="stretch"):
            save_feedback(item["id"], -1)
            st.rerun()
        open_it.link_button(how_to_try(item)[1], item["url"], width="stretch")
        with right:
            details(item)


# ---------- page ----------

conn = db.connect()
rated = conn.execute("SELECT COUNT(*) FROM items WHERE feedback IS NOT NULL").fetchone()[0]

# A small pop-up in the corner after each click, so you know it was saved.
if "saved_message" in st.session_state:
    st.toast(st.session_state.pop("saved_message"), icon="✅")

st.title("📡 AI Radar")
st.progress(min(rated / GOAL, 1.0), text=f"You rated {rated} of {GOAL} · Phase 2 starts at {GOAL}")
st.caption(LEGEND)

quick_tab, top_tab, all_tab = st.tabs(["⚡ Quick rate", "🏆 Top 5", "📋 All"])

# ---- ⚡ Quick rate: one card at a time ----
with quick_tab:
    if "skipped" not in st.session_state:
        st.session_state.skipped = []  # items you skipped during this visit

    candidates = conn.execute(
        "SELECT * FROM items WHERE feedback IS NULL AND score > 0 AND one_liner IS NOT NULL "
        "ORDER BY score DESC"
    ).fetchall()
    candidates = [c for c in candidates if c["id"] not in st.session_state.skipped]

    if not candidates:
        st.success("All done for now! Come back tomorrow for new items. 🎉")
    else:
        item = candidates[0]
        st.caption(f"{len(candidates)} left to rate")
        with st.container(border=True):
            show_media(st, item, 420, autoplay=True)  # the one big card plays by itself, muted
            st.markdown(f'<div class="big-emoji">{item["emoji"] or "📡"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="one-liner">{item["one_liner"]}</div>', unsafe_allow_html=True)
            st.markdown(chips(item), unsafe_allow_html=True)
            st.markdown(explain_boxes(item), unsafe_allow_html=True)
            st.link_button(how_to_try(item)[1], item["url"], width="stretch")

            # You don't need to understand everything: only whether the topic attracts you.
            st.markdown('<div class="question">Would you like to see more things like this?</div>',
                        unsafe_allow_html=True)
            like, skip, dislike = st.columns(3)
            if like.button("👍 Yes", key="q-like", width="stretch", type="primary"):
                save_feedback(item["id"], 1)
                st.rerun()
            if skip.button("Skip", key="q-skip", width="stretch"):
                st.session_state.skipped.append(item["id"])
                st.rerun()
            if dislike.button("👎 No", key="q-dislike", width="stretch"):
                save_feedback(item["id"], -1)
                st.rerun()
            details(item)

# ---- 🏆 Top 5 ----
with top_tab:
    top = rank.top_five(conn)
    if not top:
        st.info("Nothing ranked yet. Run: python morning.py")
    for item in top:
        small_card(item, "top")

# ---- 📋 All, filtered by kind ----
with all_tab:
    kinds = ["All"] + list(KIND_ICONS)
    choice = st.radio("Show", kinds, horizontal=True,
                      format_func=lambda k: k if k == "All" else f"{KIND_ICONS[k]} {k}")
    query = "SELECT * FROM items WHERE score > 0"
    params = []
    if choice != "All":
        query += " AND kind = ?"
        params.append(choice)
    query += " ORDER BY score DESC LIMIT 40"
    # fetchall() = read everything NOW and close the read, so a 👍/👎 click can write.
    for item in conn.execute(query, params).fetchall():
        small_card(item, "all")

conn.close()
