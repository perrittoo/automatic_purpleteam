import json, sys, re, random, os
from dataclasses import dataclass, field
import time
from typing import List, Dict, Any, Iterable, Set, Optional
from collections import defaultdict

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

def normalize_platforms(ability: Dict[str, Any]) -> Set[str]:
    plats = set()
    for ex in ability.get("executors") or []:
        p = ex.get("platform")
        if p:
            plats.add(p.lower())
    return plats or {"-"}

def technique_root(tid: str) -> str:
    """T1059.001 -> T1059 ; T1059 -> T1059"""
    tid = (tid or "").upper()
    return tid.split(".")[0] if tid else ""

def technique_match(ability_tid: str, wanted: Set[str]) -> bool:
    """
    Khớp nếu:
    - ability_tid ∈ wanted
    - hoặc root(ability_tid) ∈ wanted
    - hoặc ability_tid là sub-technique của 1 id trong wanted (vd wanted có T1059, ability là T1059.001)
    """
    if not ability_tid:
        return False
    ability_tid = ability_tid.upper()
    aroot = technique_root(ability_tid)
    # exact hoặc root trong wanted
    if ability_tid in wanted or aroot in wanted:
        return True
    # hoặc wanted chứa cha, ability là con (đã bao bởi aroot in wanted ở trên)
    # hoặc wanted là con, ability là cha:
    for w in wanted:
        wroot = technique_root(w)
        if w == aroot:  # wanted con, ability cha -> cho phép
            return True
        if wroot == aroot:  # cùng gốc
            return True
        if ability_tid.startswith(wroot + ".") or w.startswith(aroot + "."):
            return True
    return False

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

def filter_windows_and_tech(all_abs: List[Dict[str, Any]], wanted_tids: Set[str]) -> List[AbilityRef]:
    out: List[AbilityRef] = []
    added_techniques = set()
    for a in all_abs:
        # platform = windows?
        plats = normalize_platforms(a)
        if "windows" not in plats:
            continue
        tid = (a.get("technique_id") or a.get("technique") or "").upper()

        if technique_match(tid, wanted_tids):
            out.append(to_ref(a))
            added_techniques.add(tid) if tid not in wanted_tids else None

    chosen_technique = list(wanted_tids)  # khởi tạo với wanted_tids
    for technique in wanted_tids:
        temp = [t for t in added_techniques if t.startswith(technique_root(technique))]
        chosen_technique.append(random.choice(temp) if temp else technique)
    return out, chosen_technique

def pick_range_per_tech(refs: List[AbilityRef], chosen_technique: List[str]) -> List[AbilityRef]:
    min_k = 1
    max_k = 3
    
    rnd = random.Random(time.time())
    by_tid: Dict[str, List[AbilityRef]] = defaultdict(list)
    for r in refs:
        if r.technique_id in chosen_technique:
            by_tid[r.technique_id].append(r)
    picked: List[AbilityRef] = []
    seen_ids: Set[str] = set()


    for tid, pool in by_tid.items():
        if not pool:
            continue
        rnd.shuffle(pool)
        # số cần lấy cho kỹ thuật này
        k = max(min_k, 0)
        k = min(k, len(pool))
        if max_k is not None:
            k = min(max_k, len(pool))
            if k < min_k:
                k = min(len(pool), min_k)
        # lấy k phần tử (tránh trùng ability_id)
        count = 0
        for r in pool:
            if r.ability_id in seen_ids:
                continue
            picked.append(r)
            seen_ids.add(r.ability_id)
            count += 1
            if count >= k:
                break
    return picked

def sort_by_phase_then_name(refs: List[AbilityRef]) -> List[AbilityRef]:
    def rank(t: str) -> int:
        return PHASE_RANK.get(t, len(PHASE_ORDER) - 1)  # mặc định "other" ở cuối
    return sorted(refs, key=lambda r: (rank(r.tactic_norm), r.tactic_norm, r.name.lower()))


def create_profile_from_techniques(technique_ids):
    wanted_tids = {t.strip().upper() for t in technique_ids.split(",") if t.strip()}
    if not wanted_tids:
        print("Danh sách technique_id trống.")
        sys.exit(1)

    abilities = load_abilities()

    refs, chosen_technique = filter_windows_and_tech(abilities, wanted_tids)
    if not refs:
        print("Không tìm thấy ability WINDOWS nào khớp technique yêu cầu.")
        sys.exit(2)

    picked = pick_range_per_tech(refs, chosen_technique)
    picked_sorted = sort_by_phase_then_name(picked)
    
    
    if not picked_sorted:
        print("Không có ability nào được chọn.")
        return

    grouped: Dict[str, List[AbilityRef]] = defaultdict(list)
    for r in picked_sorted:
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
    needed: Set[str] = set()
    used_by: Dict[str, List[str]] = defaultdict(list)
    for r in picked_sorted:
        for t in r.needs:
            needed.add(t)
            used_by[t].append(f"{r.name} ({r.technique_id})")
            
    print("\n=== TRAITS CẦN CÓ (gộp) ===")
    if not needed:
        print("- (không yêu cầu)")
    else:
        for tr in sorted(needed):
            print(f"- {tr}   ← dùng bởi: {'; '.join(used_by[tr])}")

    return adversary_profile
