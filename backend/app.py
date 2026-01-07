from __future__ import annotations

import time
from pathlib import Path
from typing import Any


from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from recommender import recommend_one
from cache import FileCache
from pokeapi import PokeAPI
from team import analyze_team
from ai_coach import coach_team

load_dotenv()

app = FastAPI(title="Pokemon Team Builder API")

cache = FileCache(root=Path(__file__).parent / ".cache")
api = PokeAPI(cache=cache)

_LAST: list[float] = []
WINDOW = 60
MAX_CALLS = 10


class AnalyzeRequest(BaseModel):
    pokemon: list[str] = Field(..., min_length=1, max_length=6)


class CoachRequest(BaseModel):
    pokemon: list[str] = Field(..., min_length=1, max_length=6)
    constraints: dict[str, Any] | None = None

class RecommendRequest(BaseModel):
    pokemon: list[str] = Field(..., min_length=1, max_length=6)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
def do_analyze(req: AnalyzeRequest) -> dict[str, Any]:
    try:
        return analyze_team(req.pokemon, api)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/coach")
def do_coach(req: CoachRequest) -> dict[str, Any]:
    now = time.time()
    global _LAST
    _LAST = [t for t in _LAST if now - t < WINDOW]
    if len(_LAST) >= MAX_CALLS:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    _LAST.append(now)

    try:
        analysis = analyze_team(req.pokemon, api)
        return coach_team(analysis, req.constraints)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/recommend")
def do_recommend(req: RecommendRequest) -> dict[str, Any]:
    try:
        return recommend_one(req.pokemon, api)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
