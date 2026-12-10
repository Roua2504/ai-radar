# screenshots.py - find a real picture AND a demo video of each item, so you SEE it.
#
# It only READS public pages; it never downloads or runs anyone's code.
#   GitHub project     -> screenshot + demo video in its README
#   Hugging Face model -> picture + video in its model card (README)
#   arXiv paper        -> the paper's first figure (papers have no videos)
#   Website            -> the preview image/video the site gives to social networks
#
# Videos can be: a file (.mp4/.webm), a video uploaded to GitHub, or a YouTube link.
#
#   python screenshots.py      -> check every item not checked yet
#   python screenshots.py 5    -> only 5 (quick test)

import re
import sys
import time
from urllib.parse import urljoin

import httpx

import db

HEADERS = {"User-Agent": "ai-radar-learning-project"}

# Pictures we don't want: badges ("build passing", "license MIT"), icons, logos.
SKIP_WORDS = ["badge", "shields.io", "logo", "icon", "avatar", "sponsor", "star-history",
              "contrib.rocks", "buymeacoffee", "ko-fi", "discord", "twitter", "license",
              "support", "donate", "qrcode", "wechat"]
# Pictures we prefer when a page has several: they usually show the real thing in use.
PREFER_WORDS = ["screenshot", "demo", "preview", "example", "showcase", "teaser", "result"]
PICTURE_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".webp")
VIDEO_ENDINGS = (".mp4", ".webm", ".mov")


# ---------- pictures ----------

def is_good_picture(url):
    low = url.lower().split("?")[0]
    return low.endswith(PICTURE_ENDINGS) and not any(word in low for word in SKIP_WORDS)


def pictures_in(text):
    # Find picture links in Markdown  ![alt](link)  and in HTML  <img src="link">.
    markdown = re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)", text)
    html = re.findall(r"<img[^>]+src=[\"']([^\"']+)", text, flags=re.IGNORECASE)
    return markdown + html


def make_full(link, base):
    if not link.startswith("http"):
        # "./docs/a.png" and "/docs/a.png" both mean "docs/a.png" inside the project
        link = re.sub(r"^\./|^/", "", link)
    return urljoin(base, link)


def best_picture(links, base):
    good = [full for full in (make_full(link, base) for link in links) if is_good_picture(full)]
    # A picture called "screenshot" or "demo" beats the first one (often a banner).
    for picture in good:
        if any(word in picture.lower() for word in PREFER_WORDS):
            return picture
    # Banners and headers are pretty but don't show the thing working: use them last.
    for picture in good:
        if not any(word in picture.lower() for word in ["banner", "header", "cover", "hero"]):
            return picture
    return good[0] if good else ""


# ---------- videos ----------

def video_in(text, base):
    # 1. YouTube: we keep only the video id, saved as "youtube:ID".
    youtube = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([\w-]{11})", text)
    # 2. <video src="..."> or <source src="..."> tags.
    tag = re.search(r"<(?:video|source)[^>]+src=[\"']([^\"']+)", text, flags=re.IGNORECASE)
    # 3. A link to a video file.
    file = re.search(r"(?:\(|\s|^|[\"'])((?:https?://|\./|/)?[\w./%-]+\.(?:mp4|webm|mov))\b",
                     text, flags=re.IGNORECASE | re.MULTILINE)
    # 4. GitHub upload: a bare https://github.com/user-attachments/assets/<id> on its own
    #    line. (The same kind of link inside an image tag is a picture, not a video.)
    upload = re.search(r"^\s*(https://github\.com/(?:user-attachments/assets|[\w.-]+/[\w.-]+/assets/\d+)"
                       r"/[0-9a-f-]{36})\s*$", text, flags=re.MULTILINE)
    if tag:
        return make_full(tag.group(1), base)
    if upload:
        return upload.group(1)
    if file:
        return make_full(file.group(1), base)
    if youtube:
        return "youtube:" + youtube.group(1)
    return ""


def is_real_video(link):
    # A README can mention "clip.mp4" in its instructions without the file existing.
    # Ask for only the first 1 KB ("Range") and check the answer says it's a video.
    if not link or link.startswith("youtube:"):
        return bool(link)
    try:
        response = httpx.get(link, headers={**HEADERS, "Range": "bytes=0-1023"},
                             follow_redirects=True, timeout=20)
    except httpx.HTTPError:
        return False
    return response.status_code in (200, 206) and \
        response.headers.get("content-type", "").startswith("video/")


# ---------- per source ----------

def from_github(repo):  # repo = "owner/name"
    for name in ("README.md", "readme.md", "Readme.md"):
        response = httpx.get(f"https://raw.githubusercontent.com/{repo}/HEAD/{name}",
                             headers=HEADERS, timeout=15)
        if response.status_code == 200:
            base = f"https://raw.githubusercontent.com/{repo}/HEAD/"
            # GitHub turns "blob" links into raw files when we use raw.githubusercontent.com
            text = response.text.replace(f"github.com/{repo}/blob/", f"github.com/{repo}/raw/")
            return best_picture(pictures_in(text), base), video_in(text, base)
    return "", ""


def from_huggingface(model_id):
    response = httpx.get(f"https://huggingface.co/{model_id}/raw/main/README.md",
                         headers=HEADERS, timeout=15)
    if response.status_code != 200:
        return "", ""
    base = f"https://huggingface.co/{model_id}/resolve/main/"
    return best_picture(pictures_in(response.text), base), video_in(response.text, base)


def from_arxiv(abs_url):
    # http://arxiv.org/abs/2612.01234v1  ->  https://arxiv.org/html/2612.01234v1/
    paper_id = abs_url.rstrip("/").split("/abs/")[-1]
    response = httpx.get(f"https://arxiv.org/html/{paper_id}/", headers=HEADERS, timeout=20,
                         follow_redirects=True)
    time.sleep(3)  # arXiv asks for one request every 3 seconds
    if response.status_code != 200:
        return "", ""  # not every paper has an HTML version
    figures = re.findall(r"<figure.*?<img[^>]+src=[\"']([^\"']+)", response.text,
                         flags=re.IGNORECASE | re.DOTALL)
    # The figure links already start with the paper id, so we resolve them from /html/.
    return best_picture(figures, str(response.url).rstrip("/").rsplit("/", 1)[0] + "/"), ""


def meta(html, name):
    # <meta property="og:image" content="..."> = what is shown when you share the link
    found = (re.search(rf"<meta[^>]+property=[\"']{name}[\"'][^>]+content=[\"']([^\"']+)",
                       html, flags=re.IGNORECASE)
             or re.search(rf"<meta[^>]+content=[\"']([^\"']+)[\"'][^>]+property=[\"']{name}[\"']",
                          html, flags=re.IGNORECASE))
    return found.group(1) if found else ""


def from_website(url):
    response = httpx.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
    if response.status_code != 200:
        return "", ""
    base = str(response.url)
    picture, video = meta(response.text, "og:image"), meta(response.text, "og:video")
    return (urljoin(base, picture) if picture else ""), (video_in(urljoin(base, video), base) if video else "")


def find_media(item, need_picture=True):
    # Returns (picture link, video link); "" means none found.
    url = item["url"] or ""
    github = re.match(r"https?://github\.com/([^/]+/[^/#?]+)", url)
    if github:
        return from_github(github.group(1).removesuffix(".git"))
    if item["source"] == "huggingface":
        return from_huggingface(item["title"])
    if item["source"] == "arxiv":
        # Papers have no videos: only look again if the picture is still missing.
        return from_arxiv(url) if need_picture else (item["image_url"], "")
    if item["source"] == "hackernews":
        return from_website(url)
    return "", ""


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else -1
    conn = db.connect()
    items = conn.execute(
        "SELECT * FROM items WHERE image_url IS NULL OR video_url IS NULL "
        "ORDER BY score DESC LIMIT ?", (limit,)
    ).fetchall()
    print(f"Looking for pictures and videos for {len(items)} items...")
    pictures = videos = 0
    for number, item in enumerate(items, start=1):
        try:
            picture, video = find_media(item, need_picture=item["image_url"] is None)
            if not is_real_video(video):
                video = ""
        except httpx.HTTPError as error:
            print(f"  [{number}] {item['title'][:45]}: site not reachable ({type(error).__name__})")
            picture, video = item["image_url"] or "", ""
        conn.execute("UPDATE items SET image_url = ?, video_url = ? WHERE id = ?",
                     (picture, video, item["id"]))
        conn.commit()
        pictures += bool(picture)
        videos += bool(video)
        mark = "🎬" if video else ("📸" if picture else "  ")
        print(f"  [{number}/{len(items)}] {mark} {item['source']:<11} {item['title'][:45]}")
    print(f"Done: {pictures} pictures and {videos} videos found for {len(items)} items.")
    conn.close()


if __name__ == "__main__":
    main()
