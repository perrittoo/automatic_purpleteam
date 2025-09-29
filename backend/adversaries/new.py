import json, sys, re, random, os
from dataclasses import dataclass, field
import time
from typing import List, Dict, Any, Iterable, Set, Optional
from collections import defaultdict
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from sqlalchemy import String

model = SentenceTransformer('all-MiniLM-L6-v2')

# ===================== Phase Order CHUẨN (ATT&CK) =====================
PHASE_ORDER = [
    "reconnaissance",
    "resource-development",
    "initial-access",
    "execution",
    "persistence",
    "privilege-escalation",
    "defense-evasion",
    "credential-access",
    "discovery",
    "lateral-movement",
    "collection",
    "command-and-control",
    "exfiltration",
    "impact",
    "other",  # gom các tactic lạ/không map được
]
PHASE_RANK = {t: i for i, t in enumerate(PHASE_ORDER)}

# ===================== Normalize tactic/tên phase =====================
def normalize_tactic(tactic: str) -> str:
    if not tactic:
        return "other"
    t = tactic.strip().lower()

    # sửa lỗi chính tả/biến thể
    aliases = {
        "defensive-evasion": "defense-evasion",
        "commmand-and-control": "command-and-control",
        "c2": "command-and-control",
        "discovery/execution": "discovery",
        "os-credential-dumping": "credential-access",
        "credential-dumping": "credential-access",
        "build-capabilities": "resource-development",
        "stage-capabilities": "resource-development",
        "technical-information-gathering": "reconnaissance",
        "multiple": "other",
        "x": "other",
        # sub-technique name string (rare)
        "hijack-execution-flow---dll-search-order-hijacking": "privilege-escalation",
    }
    if t in aliases:
        t = aliases[t]

    # nếu khớp exact chuẩn
    if t in PHASE_RANK:
        return t
    # nếu là variant có dấu gạch/space… thử map nhanh
    t = t.replace("_", "-").replace(" ", "-")
    return t if t in PHASE_RANK else "other"

# ===================== Helpers =====================
PLACEHOLDER_RE = re.compile(r"#\{([a-zA-Z0-9_.-]+)\}")

def load_abilities() -> List[Dict[str, Any]]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base_dir, 'abilities.json')
    with open(path, "r", encoding="utf-8") as f:
        blob = json.load(f)
    
    if isinstance(blob, list):
        return blob
    if isinstance(blob, dict):
        if "abilities" in blob and isinstance(blob["abilities"], list):
            return blob["abilities"]
        return list(blob.values())
    raise ValueError("abilities.json không hợp lệ (mong đợi list hoặc dict).")

def extract_placeholders(text: Optional[str]) -> Set[str]:
    if not text:
        return set()
    return set(PLACEHOLDER_RE.findall(text))

def iter_executor_commands(ability: Dict[str, Any]) -> Iterable[str]:
    for ex in ability.get("executors") or []:
        cmd = ex.get("command")
        if isinstance(cmd, str):
            yield cmd
        for v in ex.get("variants") or []:
            if isinstance(v, str):
                yield v

def extract_inputs_from_ability(ability: Dict[str, Any]) -> Set[str]:
    needs = set()
    # 1) placeholders từ command/variants
    for cmd in iter_executor_commands(ability):
        needs |= extract_placeholders(cmd)
    # 2) best-effort requirements (schema có thể khác)
    reqs = ability.get("requirements") or []
    if isinstance(reqs, list):
        for r in reqs:
            v = r.get("value")
            if isinstance(v, str):
                needs |= extract_placeholders(v)
            facts = r.get("facts") or r.get("fact")
            if isinstance(facts, list):
                needs |= set(facts)
            elif isinstance(facts, str):
                needs.add(facts)
    return needs



# ===================== Data classes =====================
@dataclass
class AbilityRef:
    ability_id: str
    tactic_norm: str
    techniqueName: str
    technique_id: str
    name: str
    description: str
    command: str
    needs: Set[str] = field(default_factory=set)
    raw: Dict[str, Any] = field(default_factory=dict)

# ===================== Pipeline =====================
def to_ref(ability: Dict[str, Any]) -> AbilityRef:
    tid = (ability.get("technique_id") or ability.get("technique") or "").upper()
    tactic = normalize_tactic(ability.get("tactic") or "")
    return AbilityRef(
        ability_id = ability.get("ability_id") or ability.get("id") or ability.get("_id") or "",
        tactic_norm = tactic,
        techniqueName = ability.get("technique_name") or "unknown",
        technique_id = tid,
        name = ability.get("name") or "unknown",
        description = ability.get("description") or "",
        command = [executor.get('command') for executor in ability.get('executors') if executor.get('platform') == 'windows'][0],
        needs = extract_inputs_from_ability(ability),
        raw = ability
    )

def classify_abilities(all_abs: List[Dict[str, Any]]) -> Dict[str, Dict[str, str]]:
    classification_ability: Dict[str, Dict[str, str]] = {}
    
    for ability in all_abs:

        # Focus on ability that have Windows platform
        plats = {executor.get("platform", "").lower() for executor in ability.get("executors") or []}
        if "windows" not in plats:
            continue

        technique_id = ability.get("technique_id")
        ability_id = ability.get("ability_id")
        description = ability.get("description")

        if not technique_id or not ability_id:
            continue  # skip if missing key info

        if technique_id not in classification_ability:
            classification_ability[technique_id] = {}
        
        classification_ability[technique_id][ability_id] = description
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, 'classified_abilities.json'), 'w', encoding='utf-8') as f:
        json.dump(classification_ability, f, ensure_ascii=False, indent=4)
    
    return classification_ability

# After classified, we have 2 ways to choose technique in Caldera
#   - If the attack pattern and mapped technique ID we extracted from the report by gpt-oss-20b
#     is <= 4, each technique we can choose 2 abilities in abilities.json
#   - Else If it is >= 5, random ability can choose 2-3 abilities 
#   - Else it is >= 10, just choose ability which have the greatest point after compare with the
#     description of ability in Caldera (use Sentence-Transfomer -- all-MiniLM-L6-v2)
def compare_and_choose(tids_with_attackpattern: List[Dict[str, str]]) -> List[AbilityRef]:
    # Load abilities
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, 'classified_abilities.json'), 'r', encoding='utf-8') as f:
        classified_abilities = json.load(f)

    results = {}

    for technique_ids in tids_with_attackpattern.keys():
        attack_patterns = [tids_with_attackpattern[technique_ids]]

        # abilities dạng list of (ability_id, description)
        abilities = list(classified_abilities.get(technique_ids, {}).items())
        if not abilities:
            continue

        ability_ids, ability_descriptions = zip(*abilities)  # tách ra 2 list song song

        attack_emb = model.encode(attack_patterns)
        ability_emb = model.encode(list(ability_descriptions))

        # Cosine similarity matrix
        cos_sim_matrix = cosine_similarity(attack_emb, ability_emb)

        # Lấy top-K
        top_k = 3
        for i, pattern in enumerate(attack_patterns):
            top_indices = np.argsort(-cos_sim_matrix[i])[:top_k]
            chosen = []
            for idx in top_indices:
                aid = ability_ids[idx]
                chosen.append(aid)
            results[technique_ids] = chosen

    return results

def transform_to_refs(abilities: Dict[str, List[str]], all_abs: List[Dict[str, Any]]) -> List[AbilityRef]:
    profile = []
    for chosen_ability in abilities.values():
        profile.extend(chosen_ability)
    
    refs: List[AbilityRef] = []
    
    for ability in all_abs:
        if ability.get('ability_id') in profile:
            refs.append(to_ref(ability))

    return refs
    

def sort_by_phase_then_name(refs: List[AbilityRef]) -> List[AbilityRef]:
    def rank(t: str) -> int:
        return PHASE_RANK.get(t, len(PHASE_ORDER) - 1)  # mặc định "other" ở cuối
    return sorted(refs, key=lambda r: (rank(r.tactic_norm), r.tactic_norm, r.name.lower()))


def create_profile(chosen_abilities):
    refs = sort_by_phase_then_name(chosen_abilities)

    grouped: Dict[str, List[AbilityRef]] = defaultdict(list)
    for r in refs:
        grouped[r.tactic_norm].append(r)
    adversary_profile = []

    for phase in PHASE_ORDER:
        layer = grouped.get(phase, [])
        if not layer: 
            continue
        for r in sorted(layer, key=lambda x: x.name.lower()):
            atomic_ability = {
                "id": r.ability_id,
                "tactic": r.tactic_norm,
                "techniqueName": r.techniqueName,
                "techniqueId": r.technique_id,
                "name": r.name,
                "command": r.command,
                "description": r.description
            }
            adversary_profile.append(atomic_ability)

    # Tổng hợp traits cần có
    # needed: Set[str] = set()
    # used_by: Dict[str, List[str]] = defaultdict(list)
    # for r in refs:
    #     for t in r.needs:
    #         needed.add(t)
    #         used_by[t].append(f"{r.name} ({r.technique_id})")
            
    # print("\n=== TRAITS CẦN CÓ (gộp) ===")
    # if not needed:
    #     print("- (không yêu cầu)")
    # else:
    #     for tr in sorted(needed):
    #         print(f"- {tr}   ← dùng bởi: {'; '.join(used_by[tr])}")

    return adversary_profile

def generate_adversary_profile(tids_with_attackpattern: List[Dict[str, str]]) -> List[AbilityRef]:
    abilities = load_abilities()
    # classification_ability = classify_abilities(abilities)
    res = compare_and_choose(tids_with_attackpattern)
    refs = transform_to_refs(res, abilities)
    adversary_profile = create_profile(refs)
    return adversary_profile