from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Set, Tuple

from pokeapi import PokeAPI
from team import analyze_team, _type_multiplier  # _type_multiplier exists in your upgraded team.py


@dataclass
class CandidateScore:
    name: str
    helps_threats: List[str]
    score: float


def _resist_or_immune_defender_types(attacking_type: str, api: PokeAPI) -> Tuple[Set[str], Set[str]]:
    """
    For an attacking type A, which defender types resist it or are immune to it?
    """
    t = api.type(attacking_type)
    rel = t["damage_relations"]
    resist = {x["name"] for x in rel.get("half_damage_to", [])}
    immune = {x["name"] for x in rel.get("no_damage_to", [])}
    return resist, immune


def _pokemon_types(name: str, api: PokeAPI) -> List[str]:
    p = api.pokemon(name)
    return [t["type"]["name"] for t in p["types"]]


def _gather_candidates(
    top_threat_types: List[str],
    api: PokeAPI,
    max_per_def_type: int = 20,
    max_total: int = 90
) -> List[str]:
    """
    Pull candidates from type pages that resist/immune the threat types.
    Capped to keep it fast.
    """
    candidates: List[str] = []
    seen: Set[str] = set()

    for threat in top_threat_types:
        resist_types, immune_types = _resist_or_immune_defender_types(threat, api)
        defender_types = list(resist_types | immune_types)

        for dtyp in defender_types:
            t = api.type(dtyp)
            poke_entries = t.get("pokemon", [])[:max_per_def_type]

            for entry in poke_entries:
                nm = entry["pokemon"]["name"]
                if nm not in seen:
                    seen.add(nm)
                    candidates.append(nm)
                    if len(candidates) >= max_total:
                        return candidates

    return candidates


def recommend_one(pokemon_names: List[str], api: PokeAPI) -> Dict[str, Any]:
    """
    Recommend 1 Pokémon to add to improve the team's biggest weaknesses.

    Fast scoring:
    - Use base team's top threat types
    - For each candidate, compute candidate multiplier vs those threats only
    - Update averages with arithmetic (no full analyze per candidate)
    - Do one full analyze only for the winning candidate (for display)
    """
    base = analyze_team(pokemon_names, api)

    top_threats = base.get("top_threats", [])[:3]
    threat_types = [t["type"] for t in top_threats]

    base_details = base.get("details_by_attacking_type", {})
    n = len(pokemon_names)

    # For each threat, store the sum of multipliers across the current team
    base_sums: Dict[str, float] = {}
    for tt in threat_types:
        info = base_details.get(tt)
        if not info:
            continue
        avg = float(info.get("avg_multiplier", 1.0))
        base_sums[tt] = avg * n

    candidates = _gather_candidates(threat_types, api)

    if not candidates:
        return {
            "recommended": None,
            "reason": "No candidates found from type-based search.",
            "base_top_threats": top_threats,
        }

    existing = {x.strip().lower() for x in pokemon_names}

    best: CandidateScore | None = None

    for cand in candidates:
        if cand in existing:
            continue

        try:
            cand_types = _pokemon_types(cand, api)  # one call per candidate (cached after first run)
        except Exception:
            continue

        improvement = 0.0
        helps: List[str] = []

        for tt in threat_types:
            if tt not in base_sums:
                continue

            cand_mult = _type_multiplier(tt, cand_types, api)  # cheap after caching type data
            new_avg = (base_sums[tt] + cand_mult) / (n + 1)

            old_avg = base_sums[tt] / n
            delta = old_avg - new_avg
            improvement += delta

            if cand_mult == 0.0 or cand_mult < 1.0:
                helps.append(tt)

        # small bonus if it helps the biggest threat
        if threat_types and threat_types[0] in helps:
            improvement += 0.15

        score = round(improvement, 3)
        if best is None or score > best.score:
            best = CandidateScore(
                name=cand,
                helps_threats=sorted(set(helps)),
                score=score
            )

    if best is None:
        return {
            "recommended": None,
            "reason": "No valid candidates could be scored.",
            "base_top_threats": top_threats,
        }

    # One full analysis for display, only for the winner
    new_analysis = analyze_team(pokemon_names + [best.name], api)

    return {
        "recommended": {
            "name": best.name,
            "helps_against": best.helps_threats,
            "score": best.score,
        },
        "base_top_threats": top_threats,
        "new_top_threats_if_added": new_analysis.get("top_threats", [])[:5],
    }
