import os, re, justext
from typing import List

# Text cleaning utilities
HEADER_FOOTER_PATTERNS = [
]

DATETIME_PATTERNS = [
]

# def justext_text(text: str) -> str:
#     paragraphs = justext.justext(text, justext.get_stoplist("English"))
#     return "\n".join([p.text for p in paragraphs if not p.is_boilerplate])

def drop_repeating_lines(text: str, min_repeats: int = 3) -> str:
    from collections import Counter
    lines = text.splitlines()
    cnt = Counter([l.strip() for l in lines if l.strip()])
    common = {t for t, c in cnt.items() if c >= min_repeats and len(t) >= 6}
    kept = [l for l in lines if l.strip() not in common]
    return "\n".join(kept)

def remove_header_footer_datetime(text: str) -> str:
    out_lines = []
    for l in text.splitlines():
        ls = l.strip()
        if any(re.search(p, ls, re.IGNORECASE) for p in HEADER_FOOTER_PATTERNS):
            continue
        if any(re.search(p, ls) for p in DATETIME_PATTERNS):
            continue
        out_lines.append(l)
    return "\n".join(out_lines)

def fix_hyphenation_and_join(text: str) -> str:
    """Join hyphenated breaks: exam-\nple -> example"""
    s = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)
    """If previous line doesn't end a sentence, merge newline into space: "cmd\nwith" -> "cmd with" """
    s = re.sub(r"([^\.\!\?\:])\n(?=[a-z])", r"\1 ", s)
    return s

def normalize_whitespace(text: str) -> str:
    s = re.sub(r"[ \t]+", " ", text)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def drop_symbol_heavy_lines(text: str, min_alpha_ratio: float = 0.35, min_len: int = 25) -> str:
    def alpha_ratio(line: str) -> float:
        if not line: return 0.0
        letters = sum(ch.isalpha() for ch in line)
        return letters / max(1, len(line))
    kept = []
    for l in text.splitlines():
        if len(l) > min_len and alpha_ratio(l) < min_alpha_ratio:
            continue
        kept.append(l)
    return "\n".join(kept)

def clean_and_standardize(s: str) -> str:
    s = drop_repeating_lines(s, min_repeats=3)
    s = remove_header_footer_datetime(s)
    s = fix_hyphenation_and_join(s)
    s = normalize_whitespace(s)
    s = drop_symbol_heavy_lines(s)
    return s

# =========================
# Sentence splitting
# =========================
def split_sentences(text: str) -> List[str]:
    """
    Heuristic splitter:
    - Treat double newlines as paragraph boundaries
    - Within a paragraph, split on punctuation followed by space+capital
    - Preserve sentences >= 5 chars
    """
    paras = re.split(r"\n{2,}", text)
    sents: List[str] = []
    for p in paras:
        p = p.strip()
        if not p:
            continue
        p = re.sub(r"\n+", " ", p)  # collapse single newlines inside paragraph
        # Split on ., !, ? followed by space+Capital or end-of-string
        chunks = re.split(r"(?<=[\.\!\?])\s+(?=[A-Z])", p)
        for c in chunks:
            c = c.strip()
            # remove trailing artifacts like stray hyphens
            c = re.sub(r"\s*-\s*$", "", c)
            if len(c) >= 5:
                sents.append(c)
    return sents

def clean_text(output_dir: str, rawtext_path: str):
    os.makedirs(output_dir, exist_ok=True)

    # 1) Read output from cyobstract
    with open(rawtext_path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()

    # 2) Justext
    # text = justext_text(raw)

    # 3) Clean & standardize
    cleaned = clean_and_standardize(raw)

    # 4) Split into sentences
    sentences = split_sentences(cleaned)
    with open(os.path.join(output_dir, "sentences.txt"), "w", encoding="utf-8") as f:
        for s in sentences:
            f.write(s + "\n")
            