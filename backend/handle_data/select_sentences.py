import os, re, json, numpy as np
from typing import List, Tuple
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# -------------------- ATT&CK loader / cache --------------------

def load_enterprise_attack_texts(attack_json_path: str) -> Tuple[List[str], List[str]]:
    """
    Extract 'attack-pattern' from dataset.txt.
    The text file format is
    ID - Name
    Description (can be multiple lines)
    Returns:
      - texts: listing the present strings (id + name + description) to embed
    """
    texts, ids = [], set()
    # attack_json_path = os.path.join(os.path.dirname(__file__), attack_json_path)
    with open(attack_json_path, "r", encoding="utf-8") as f:
        while True:
            line = f.readline().strip()
            if not line: break
            
            if re.match(r"^T\d{4}(\.\d{3})? - .+", line):
                temps = line.split(" - ")
                if len(temps) == 2:
                    id = temps[0].strip()
                    name = re.sub(r"\s+", " ", temps[1].strip())
                else:
                    print(f'There something wrong with this line: {line}')
            description = re.sub(r"\[\d+\]", "", f.readline().strip())
            texts.append(description)
            ids.add(f'{id} - {name}')
    texts.extend(list(ids))
    return texts
  
# Keep sentences that near the technique id and description the report provide
def keep_sentences_by_technique(sentences: List[str]) -> Tuple[List[str], int]:
    technique_id_regex = r"T\d{4}(\.\d{3})?"
    kept_sentences = []
    seen = set()
    count_technique = 0

    for i, sentence in enumerate(sentences):
        if re.search(technique_id_regex, sentence):
            # count the number of ID in the sentence
            count_technique += len(re.findall(technique_id_regex, sentence))

            # add the previous sentence (if exists and not added yet)
            if i - 1 >= 0 and sentences[i - 1] not in seen:
                kept_sentences.append(sentences[i - 1])
                seen.add(sentences[i - 1])

            # add the current sentence (if not added yet)
            if sentence not in seen:
                kept_sentences.append(sentence)
                seen.add(sentence)

            # add the next sentence (if exists and not added yet)
            if i + 1 < len(sentences) and sentences[i + 1] not in seen:
                kept_sentences.append(sentences[i + 1])
                seen.add(sentences[i + 1])

    return kept_sentences, count_technique
  
  
def build_or_load_attack_embeddings(cache_path: str,
                                    attack_json_path: str,
                                    embed_model: str = "all-MiniLM-L6-v2"
                                   ) -> Tuple[np.ndarray, List[str]]:
    """
    If cache (.npz) exists -> load.
    Otherwise: read enterprise-attack.json, encode and cache:
      - emb_attack: (N, d) normalized embeddings
      - texts: list of texts used for embedding
    """
    cache_path = os.path.join(os.path.dirname(__file__), cache_path)
    if cache_path and os.path.isfile(cache_path):
        cache = np.load(cache_path, allow_pickle=True)
        emb_attack = cache["emb_attack"]
        texts = cache["texts"].tolist()
        return emb_attack, texts

    texts = load_enterprise_attack_texts(attack_json_path)
    if not texts:
        raise ValueError("Failed to read attack-pattern from enterprise-attack.json")

    st = SentenceTransformer(embed_model)
    emb_attack = st.encode(texts, normalize_embeddings=True, convert_to_numpy=True)

    if cache_path:
        np.savez_compressed(cache_path, emb_attack=emb_attack, texts=np.array(texts, dtype=object))

    return emb_attack, texts


# -------------------- Sentences embedding / scoring --------------------

def embed_sentences(sentences: List[str], model_name="all-MiniLM-L6-v2") -> np.ndarray:
    st = SentenceTransformer(model_name)
    return st.encode(sentences, normalize_embeddings=True, convert_to_numpy=True)

def score_sentences_by_attack(sent_emb: np.ndarray, attack_emb: np.ndarray) -> np.ndarray:
    """
    Return the max cosine similarity score of each sentence against the ATT&CK techniques.
    """
    # (N, d) x (d, M) -> (N, M) then take max over axis M
    sims = sent_emb @ attack_emb.T
    return sims.max(axis=1)


# -------------------- Dedup & selection --------------------

def dedup_by_cosine(sentences: List[str], embeddings: np.ndarray, sim_th: float = 0.92) -> List[int]:
    kept_idx = []
    used = np.zeros(len(sentences), dtype=bool)
    for i in range(len(sentences)):
        if used[i]: continue
        kept_idx.append(i)
        sims = (embeddings[i:i+1] @ embeddings.T).ravel()
        dup_idx = np.where(sims >= sim_th)[0]
        used[dup_idx] = True
    return kept_idx

def select_by_threshold_or_topk(scores: np.ndarray, top_k: int, min_score: float) -> List[int]:
    idx = np.where(scores >= min_score)[0]
    if len(idx) == 0:
        order = np.argsort(-scores)[:min(top_k, len(scores))]
        return order.tolist()
    order = idx[np.argsort(-scores[idx])]
    return order[:min(top_k, len(order))].tolist()


# -------------------- IO helpers --------------------

def read_sentences(path: str) -> List[str]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        sents = [ln.strip() for ln in f if ln.strip()]
    return sents, len(sents)

def write_lines(file, lines: List[str]):
    for ln in lines:
        file.write(ln.rstrip() + "\n")

# -------------------- Main --------------------

def select_sentences(output_dir: str, input_file: str):
    outfile = open(os.path.join(output_dir, "selected_sentences.txt"), "w", encoding="utf-8")
    
    # 1) Read sentences & embed
    sentences, num_sentences = read_sentences(input_file)
    
    # If num_sentences is less than 100, return immediately
    if num_sentences < 100:
        outfile.write('\n'.join(sentences))
        return
    
    # 2.1) Get technique id and description from the report if author provided
    selected_sentences, count_technique = keep_sentences_by_technique(sentences)
    outfile.write('\n'.join(selected_sentences))
    
    # If there are too few techniques, find more in the report, else return immediately.
    if count_technique >= 5:
        return
    
    # 2.2) Load/calc ATT&CK embeddings (with cache)
    emb_attack, _ = build_or_load_attack_embeddings(
        cache_path='enterprise_attack_embeds.npz',
        attack_json_path='dataset.txt',
        embed_model='all-MiniLM-L6-v2'
    )

    if not sentences:
        print("No sentences found in input.")
        return
    sent_emb = embed_sentences(sentences, model_name='all-MiniLM-L6-v2')

    # 3) Deduplicate before scoring (saves compute for very large inputs)
    kept_idx = dedup_by_cosine(sentences, sent_emb, sim_th=0.92)
    sentences_dedup = [sentences[i] for i in kept_idx]
    sent_emb_dedup = sent_emb[kept_idx]

    # 4) Scoring by max cosine against ATT&CK
    scores = score_sentences_by_attack(sent_emb_dedup, emb_attack)

    # 5) Select sentences
    sel_idx = select_by_threshold_or_topk(scores, top_k=300, min_score=0.45)
    selected_sentences = [sentences_dedup[i] for i in sel_idx]
    not_selected_sentences = [sentences_dedup[i] for i in range(len(sentences_dedup)) if i not in sel_idx]
    print(f"Not selected {len(not_selected_sentences)} sentences out of {len(sentences)} (dedup from {len(sentences)})")
    with open(os.path.join(output_dir, "not_selected_sentences.txt"), "w", encoding="utf-8") as f:
        write_lines(f, not_selected_sentences)

    # 6) Save outputs
    write_lines(outfile, selected_sentences)