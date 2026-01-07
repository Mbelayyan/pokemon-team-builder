from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from pokeapi import PokeAPI

ALL_TYPES = [
    "normal","fire","water","electric","grass","ice","fighting","poison","ground",
    "flying","psychic","bug","rock","ghost","dragon","dark","steel","fairy"
]


@dataclass
class TeamMember:
    name: str
    types: List[str]


def _member_from_pokemon(name: str, api: PokeAPI) -> TeamMember:
    p = api.pokemon(name)
    types = [t["type"]["name"] for t in p["types"]]
    return TeamMember(name=p["name"], types=types)


def _type_multiplier(attacking: str, defender_types: List[str], api: PokeAPI) -> float:
    """
    Damage multiplier when an ATTACKING type hits a defender with 1 or 2 types.
    """
    t = api.type(attacking)
    rel = t["damage_relations"]

    double_to = {x["name"] for x in rel.get("double_damage_to", [])}
    half_to = {x["name"] for x in rel.get("half_damage_to", [])}
    no_to = {x["name"] for x in rel.get("no_damage_to", [])}

    mult = 1.0
    for d in defender_types:
        if d in no_to:
            mult *= 0.0
        elif d in double_to:
            mult *= 2.0
        elif d in half_to:
            mult *= 0.5
        else:
            mult *= 1.0
    return mult


def _defensive_summary(members: List[TeamMember], api: PokeAPI) -> Dict[str, Any]:
    """
    For each incoming attacking type, compute which team members are weak/resist/immune.
    """
    details_by_attacking_type: Dict[str, Dict[str, Any]] = {}

    for atk in ALL_TYPES:
        per_member: Dict[str, float] = {}
        for m in members:
            per_member[m.name] = _type_multiplier(atk, m.types, api)

        values = list(per_member.values())
        avg_mult = sum(values) / len(values)

        weak = [n for n, v in per_member.items() if v > 1.0]
        resist = [n for n, v in per_member.items() if 0.0 < v < 1.0]
        immune = [n for n, v in per_member.items() if v == 0.0]

        double_weak = [n for n, v in per_member.items() if 1.5 <= v < 4.0]
        quad_weak = [n for n, v in per_member.items() if v >= 4.0]

        details_by_attacking_type[atk] = {
            "avg_multiplier": round(avg_mult, 2),
            "weak_members": weak,
            "resist_members": resist,
            "immune_members": immune,
            "double_weak": double_weak,
            "quad_weak": quad_weak,
            "member_multipliers": {k: round(v, 2) for k, v in per_member.items()},
        }

    # Rank threats by avg multiplier, then by number of weak members
    ranked = sorted(
        details_by_attacking_type.items(),
        key=lambda kv: (kv[1]["avg_multiplier"], len(kv[1]["weak_members"])),
        reverse=True
    )[:6]

    top_threats = []
    for t, info in ranked:
        top_threats.append({
            "type": t,
            "avg_multiplier": info["avg_multiplier"],
            "weak_members": len(info["weak_members"]),
        })

    return {
        "top_threats": top_threats,
        "details_by_attacking_type": details_by_attacking_type,
    }


def _offensive_coverage(members: List[TeamMember], api: PokeAPI) -> Dict[str, Any]:
    """
    Offensive coverage based on STAB-only attacks.
    For each defender type, compute the best multiplier the team can achieve
    using any member's own type(s) as attacking types.
    """
    # Collect all attacking types the team "has" (STAB types)
    team_attack_types = sorted({t for m in members for t in m.types})

    best_vs: Dict[str, Dict[str, Any]] = {}
    uncovered: List[str] = []
    covered_super_effective: List[str] = []

    for defender in ALL_TYPES:
        best_mult = 0.0
        best_attackers: List[str] = []

        for atk in team_attack_types:
            mult = _type_multiplier(atk, [defender], api)
            if mult > best_mult:
                best_mult = mult
                best_attackers = [atk]
            elif mult == best_mult and mult != 0.0:
                best_attackers.append(atk)

        best_mult = round(best_mult, 2)
        best_vs[defender] = {
            "best_multiplier": best_mult,
            "best_attacking_types": sorted(set(best_attackers)),
        }

        # Coverage definition:
        # covered if you can hit it super effectively (2x)
        if best_mult >= 2.0:
            covered_super_effective.append(defender)
        else:
            uncovered.append(defender)

    coverage_score = round(len(covered_super_effective) / len(ALL_TYPES), 3)

    return {
        "team_attack_types": team_attack_types,
        "coverage_score": coverage_score,
        "covered_types_super_effective": covered_super_effective,
        "uncovered_types_no_super_effective": uncovered,
        "best_vs_defender_type": best_vs,
    }


def analyze_team(pokemon_names: List[str], api: PokeAPI) -> Dict[str, Any]:
    if not (1 <= len(pokemon_names) <= 6):
        raise ValueError("Team size must be between 1 and 6.")

    members = [_member_from_pokemon(n, api) for n in pokemon_names]

    defensive = _defensive_summary(members, api)
    offense = _offensive_coverage(members, api)

    return {
        "team": [{"name": m.name, "types": m.types} for m in members],
        "top_threats": defensive["top_threats"],
        "details_by_attacking_type": defensive["details_by_attacking_type"],
        "offensive_coverage": offense,
    }
