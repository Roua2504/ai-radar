# collect_arxiv.py - step 1.1: fetch the newest AI research papers from arXiv.
#
# arXiv (arxiv.org) is where AI researchers publish papers, often before
# anyone talks about them. It offers a free API: a door for programs.

import arxiv

import db

# Which papers to fetch. "cat:" means category:
#   cs.AI = artificial intelligence, cs.CL = language (LLMs), cs.LG = machine learning
QUERY = "cat:cs.AI OR cat:cs.CL OR cat:cs.LG"
HOW_MANY = 50


def collect():
    # The client follows arXiv's rules: it waits 3 seconds between requests.
    client = arxiv.Client()
    search = arxiv.Search(
        query=QUERY,
        max_results=HOW_MANY,
        sort_by=arxiv.SortCriterion.SubmittedDate,  # newest first
    )

    conn = db.connect()
    new = 0
    for paper in client.results(search):
        is_new = db.save_item(
            conn,
            item_id="arxiv:" + paper.get_short_id(),
            source="arxiv",
            title=" ".join(paper.title.split()),  # remove line breaks inside titles
            url=paper.entry_id,
            text=" ".join(paper.summary.split()),
            published=paper.published.isoformat(),
        )
        new += is_new
    conn.commit()  # actually write the changes to the file
    # (papers have no stars or likes, so popularity stays empty)
    conn.close()
    print(f"arXiv: {new} new papers saved (out of {HOW_MANY} checked).")


if __name__ == "__main__":
    collect()
