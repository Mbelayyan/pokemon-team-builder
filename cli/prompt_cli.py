from __future__ import annotations

from typing import List, Dict, Any
import requests

API_BASE = "http://127.0.0.1:8000"

GREEN = "\x1b[32m"
RED = "\x1b[31m"
CYAN = "\x1b[36m"
DIM = "\x1b[2m"
RESET = "\x1b[0m"


def normalize_name(s: str) -> str:
    return s.strip().lower().replace(" ", "-")


def api_health_ok() -> bool:
    try:
        requests.get(f"{API_BASE}/health", timeout=5).raise_for_status()
        return True
    except Exception:
        return False


def validate_pokemon(name: str) -> tuple[bool, str]:
    try:
        r = requests.post(
            f"{API_BASE}/api/analyze",
            json={"pokemon": [name]},
            timeout=20
        )
        if r.status_code != 200:
            return False, name
        data = r.json()
        if not data.get("team"):
            return False, name
        return True, data["team"][0]["name"]
    except Exception:
        return False, name


def ask_team() -> List[str]:
    print(f"\n{CYAN}Pokemon Team Builder{RESET}")
    print(f"{DIM}Type Pokémon one by one. Any caps are fine.{RESET}")
    print(f"{DIM}Press ENTER twice to analyze. Type 'clear' to reset. Type 'quit' to exit.{RESET}\n")

    team: List[str] = []
    last_was_empty = False

    while True:
        raw = input(f"Pokemon {len(team) + 1}/6: ").strip()

        if raw.lower() == "quit":
            return []

        # double Enter = done
        if raw == "":
            if last_was_empty:
                if not team:
                    print(f"{RED}Add at least one Pokémon first.{RESET}")
                    last_was_empty = False
                    continue
                return team
            last_was_empty = True
            continue

        last_was_empty = False

        if raw.lower() == "clear":
            team = []
            print(f"{DIM}Team cleared.{RESET}\n")
            continue

        if len(team) >= 6:
            print(f"{RED}Team is full. Press ENTER twice to analyze.{RESET}")
            continue

        name = normalize_name(raw)
        ok, canonical = validate_pokemon(name)

        if not ok:
            print(f"{RED}Could not find '{raw}'. Try again (example: rotom-wash).{RESET}")
            continue

        team.append(canonical)
        print(f"{GREEN}Added:{RESET} {canonical} {DIM}| Team: {', '.join(team)}{RESET}")


def pretty_print(result: Dict[str, Any]) -> None:
    print(f"\n{CYAN}=========== TEAM ==========={RESET}")
    for m in result.get("team", []):
        print(f"- {m['name']} ({', '.join(m['types'])})")

    print(f"\n{CYAN}====== TOP THREAT TYPES ======{RESET}")
    for t in result.get("top_threats", []):
        print(
            f"- {t['type']:<10} "
            f"avg x{t['avg_multiplier']}  "
            f"weak_members: {t['weak_members']}"
        )

    cov = result.get("offensive_coverage", {})
    score = cov.get("coverage_score")
    attack_types = cov.get("team_attack_types", [])
    uncovered = cov.get("uncovered_types_no_super_effective", [])

    if score is not None:
        print(f"\n{CYAN}====== OFFENSIVE COVERAGE ======{RESET}")
        if attack_types:
            print("Team STAB types: " + ", ".join(attack_types))
        print(f"Coverage score (2x STAB coverage): {score}")
        if uncovered:
            print("No 2x STAB vs: " + ", ".join(uncovered[:12]) + ("..." if len(uncovered) > 12 else ""))

    print("")


def analyze_team(team: List[str]) -> Dict[str, Any] | None:
    try:
        r = requests.post(
            f"{API_BASE}/api/analyze",
            json={"pokemon": team},
            timeout=60
        )
        if r.status_code != 200:
            print(f"{RED}API error:{RESET}")
            print(r.text)
            return None
        return r.json()
    except Exception as e:
        print(f"{RED}Request failed:{RESET}", e)
        return None


def get_recommendation(team: List[str]) -> Dict[str, Any] | None:
    try:
        r = requests.post(
            f"{API_BASE}/api/recommend",
            json={"pokemon": team},
            timeout=90
        )
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None


def ask_run_again() -> bool:
    while True:
        ans = input("Build another team? (y/n): ").strip().lower()
        if ans in ("y", "yes"):
            return True
        if ans in ("n", "no"):
            return False
        print("Type y or n.")


def main() -> None:
    if not api_health_ok():
        print(f"{RED}API not reachable.{RESET}")
        print("Start server with:")
        print("  cd backend")
        print("  uvicorn app:app --reload --port 8000")
        return

    while True:
        team = ask_team()
        if team == []:
            print("Goodbye.")
            return

        result = analyze_team(team)
        if result is not None:
            pretty_print(result)

            rec = get_recommendation(team)
            if rec and rec.get("recommended"):
                r = rec["recommended"]
                print(f"{CYAN}====== RECOMMENDED ADD ======{RESET}")
                print(f"Add: {r.get('name')}")
                helps = r.get("helps_against", [])
                if helps:
                    print("Helps against: " + ", ".join(helps))
                score = r.get("score")
                if score is not None:
                    print(f"Score: {score}")
                print("")

        if not ask_run_again():
            print("Goodbye.")
            return


if __name__ == "__main__":
    main()
