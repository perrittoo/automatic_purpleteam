import os, re, json
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString, Tag

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/125.0.0.0 Safari/537.36")
TIMEOUT = (10, 30)  # connect, read

# ---------------- Utils ----------------

def safe_filename(name: str) -> str:
    name = re.sub(r"[^0-9a-zA-Z._-]+", "_", name)
    return name.strip("._") or "file"

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def get_html(url: str) -> str:
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.text

def normalize_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

def markdown_escape(text: str) -> str:
    # Basic escape for MD special chars where needed in text nodes
    return text.replace("|", r"\|").replace("*", r"\*").replace("_", r"\_")

def to_md_heading(tag_name: str, text: str) -> str:
    level = int(tag_name[1]) if tag_name.startswith("h") and tag_name[1].isdigit() else 2
    level = min(max(level, 1), 6)
    return f"{'#' * level} {markdown_escape(text)}\n"

def li_to_md(li: Tag) -> str:
    # item text + nested lists as indentation
    parts = []
    for child in li.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag):
            if child.name in ("ul", "ol"):
                # nested lists handled separately outside
                continue
            parts.append(child.get_text(" ", strip=True))
    item = normalize_ws(" ".join(parts))
    return markdown_escape(item)

def table_to_json_and_md(table: Tag, tables_dir: str, idx: int) -> str:
    rows = []
    for tr in table.find_all("tr"):
        cols = tr.find_all(["th", "td"])
        vals = [normalize_ws(c.get_text(" ", strip=True)) for c in cols]
        if vals:
            rows.append(vals)
    if not rows:
        return ""

    # Normalize column count
    max_cols = max(len(r) for r in rows)
    rows = [r + [""] * (max_cols - len(r)) for r in rows]

    # Write JSON
    ensure_dir(tables_dir)
    json_name = f"table_{idx:02d}.json"
    json_path = os.path.join(tables_dir, json_name)
    
    data = {}
    for i in range(max_cols):
        for i in range(max_cols):
            data[rows[0][i]] = [row[i] for row in rows[1:] if row[i]]

    with open(json_path, "w", encoding="utf-8", newline="") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    return 

def download_image(img_url: str, base_url: str, images_dir: str) -> str:
    src = urljoin(base_url, img_url)
    parsed = urlparse(src)
    fname = safe_filename(os.path.basename(parsed.path)) or "image.jpg"
    local_path = os.path.join(images_dir, fname)

    # Avoid re-download if exists
    if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
        return local_path

    r = requests.get(src, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, stream=True)
    r.raise_for_status()
    ensure_dir(images_dir)
    with open(local_path, "wb") as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)
    return local_path


# ---------------- Core parser ----------------

def url_handling(url: str):
    outdir = 'output'
    ensure_dir(outdir)
    images_dir = os.path.join(outdir, "images")
    tables_dir = os.path.join(outdir, "tables")

    html = get_html(url)
    soup = BeautifulSoup(html, "html.parser")

    # Drop obvious noise
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # Pick main container
    container = soup.find("article") or soup.find("main") or soup.body or soup

    # Output buffers
    md_lines = []
    code_blocks = []
    table_idx = 1

    # Helper: render an element (recursive for lists/sections)
    def render_element(el: Tag, depth=0):
        nonlocal table_idx

        if isinstance(el, NavigableString):
            text = normalize_ws(str(el))
            if text:
                md_lines.append(text + "\n")
            return

        if not isinstance(el, Tag):
            return

        name = el.name.lower()

        # Headings
        if name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            title = el.get_text(" ", strip=True)
            if title:
                md_lines.append(to_md_heading(name, title).strip())
            return

        # Paragraphs
        if name == "p":
            text = el.get_text(" ", strip=True)
            if text:
                md_lines.append(markdown_escape(text))
            return

        # Blockquote
        if name == "blockquote":
            txt = el.get_text("\n", strip=True)
            if txt:
                q = "\n".join("> " + line for line in txt.splitlines())
                md_lines.append(q)
            return

        # Lists
        if name in ("ul", "ol"):
            ordered = name == "ol"
            i = 1
            for li in el.find_all("li", recursive=False):
                # Line for current li
                item_text = li_to_md(li)
                if ordered:
                    md_lines.append((" " * (depth*2)) + f"{i}. {item_text}")
                    i += 1
                else:
                    md_lines.append((" " * (depth*2)) + f"- {item_text}")
                # Nested lists
                for child in li.children:
                    if isinstance(child, Tag) and child.name in ("ul", "ol"):
                        render_element(child, depth=depth+1)
            return

        # Code / Pre (collect separately; keep a stub link in main MD)
        if name in ("pre", "code"):
            code_text = el.get_text("\n", strip=True)
            if code_text:
                code_blocks.append(code_text)
            return

        # Tables (export CSV + preview MD)
        if name == "table":
            table_to_json_and_md(el, tables_dir, table_idx)
            table_idx += 1
            return

        # Images
        if name == "img":
            src = el.get("src")
            if src:
                try:
                    download_image(src, url, images_dir)
                except Exception:
                    pass
            return

        # Horizontal rule
        if name in ("hr",):
            md_lines.append("\n---\n\n")
            return

        # Generic container: walk children to preserve order
        for child in el.children:
            render_element(child, depth=depth)

    render_element(container, depth=0)

    # Write main content
    content_md_path = os.path.join(outdir, "content.md")
    with open(content_md_path, "w", encoding="utf-8") as f:
        # Title from <title> if missing H1
        doc_title = (soup.title.get_text(strip=True) if soup.title else "").strip()
        if doc_title and not any(line.startswith("# ") for line in md_lines[:5]):
            f.write(f"# {markdown_escape(doc_title)}\n\n")
        f.write("\n".join(md_lines).strip() + "\n")

    # Write code blocks (grouped)
    code_md_path = os.path.join(outdir, "code_blocks.md")
    with open(code_md_path, "w", encoding="utf-8") as f:
        f.write("# Code Blocks\n\n")
        if not code_blocks:
            f.write("_No code blocks found._\n")
        else:
            for idx, code in enumerate(code_blocks, 1):
                fence = "```"
                code = code.replace('\n', '') + '\n'
                f.write(f"## Block {idx}\n{fence}\n{code}{fence}\n\n")
