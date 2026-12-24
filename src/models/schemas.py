"""Taifa Analytics — Pydantic v2 schemas.

Request/response validation models that decouple the API layer from the
SQLAlchemy ORM objects in :mod:`src.models.entities`.

Conventions:
* ``*Create``  — payload for POST endpoints (client-supplied fields only).
* ``*Update``  — partial payload for PATCH endpoints (everything optional).
* ``*Read``    — server response models (ORM-serialisable via ``from_attributes``).
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# --------------------------------------------------------------------------- #
# Shared config / literals
# --------------------------------------------------------------------------- #
class _OrmModel(BaseModel):
    """Base with ORM read support and strict JSON encoding."""

    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


Confederation = Literal["CAF", "UEFA", "CONMEBOL", "AFC", "OFC", "CONCACAF"]
Position = Literal["GK", "DF", "MF", "FW"]
MatchStatus = Literal["scheduled", "live", "finished", "postponed", "cancelled"]
EventType = Literal[
    "goal", "shot", "pass", "key_pass", "carry", "tackle",
    "interception", "foul", "yellow_card", "red_card", "substitution",
]


# --------------------------------------------------------------------------- #
# Competition
# --------------------------------------------------------------------------- #
class CompetitionBase(_OrmModel):
    code: str = Field(min_length=2, max_length=16)
    name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=80)
    confederation: Confederation = "CAF"


class CompetitionCreate(CompetitionBase):
    pass


class CompetitionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=80)
    confederation: Confederation | None = None
    is_active: bool | None = None


class CompetitionRead(CompetitionBase):
    id: int
    is_active: bool
    created_at: dt.datetime


# --------------------------------------------------------------------------- #
# Team
# --------------------------------------------------------------------------- #
class TeamBase(_OrmModel):
    name: str = Field(min_length=1, max_length=120)
    short_name: str | None = Field(default=None, max_length=16)
    country: str = Field(min_length=1, max_length=80)
    competition_id: int = Field(gt=0)
    founded_year: int | None = Field(default=None, ge=1850, le=2100)
    stadium: str | None = Field(default=None, max_length=120)


class TeamCreate(TeamBase):
    pass


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    short_name: str | None = Field(default=None, max_length=16)
    country: str | None = Field(default=None, min_length=1, max_length=80)
    competition_id: int | None = Field(default=None, gt=0)
    founded_year: int | None = Field(default=None, ge=1850, le=2100)
    stadium: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


class TeamRead(TeamBase):
    id: int
    is_active: bool
    created_at: dt.datetime


# --------------------------------------------------------------------------- #
# Player
# --------------------------------------------------------------------------- #
class PlayerBase(_OrmModel):
    full_name: str = Field(min_length=1, max_length=160)
    nationality: str = Field(min_length=1, max_length=80)
    position: Position
    shirt_number: int | None = Field(default=None, ge=1, le=99)
    birth_date: dt.date | None = None
    team_id: int | None = Field(default=None, gt=0)
    market_value_eur: Decimal | None = Field(default=None, ge=0)


class PlayerCreate(PlayerBase):
    pass


class PlayerUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    nationality: str | None = Field(default=None, min_length=1, max_length=80)
    position: Position | None = None
    shirt_number: int | None = Field(default=None, ge=1, le=99)
    birth_date: dt.date | None = None
    team_id: int | None = Field(default=None, gt=0)
    market_value_eur: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class PlayerRead(PlayerBase):
    id: int
    is_active: bool
    created_at: dt.datetime


# --------------------------------------------------------------------------- #
# Match
# --------------------------------------------------------------------------- #
class MatchBase(_OrmModel):
    competition_id: int = Field(gt=0)
    season: str = Field(min_length=4, max_length=16)
    match_date: dt.date
    kickoff_utc: dt.datetime | None = None
    venue: str | None = Field(default=None, max_length=160)
    round_name: str | None = Field(default=None, max_length=64)
    home_team_id: int = Field(gt=0)
    away_team_id: int = Field(gt=0)
    home_score: int | None = Field(default=None, ge=0, le=50)
    away_score: int | None = Field(default=None, ge=0, le=50)
    status: MatchStatus = "scheduled"
    is_neutral_venue: bool = False
    xg_home: float | None = Field(default=None, ge=0, le=20)
    xg_away: float | None = Field(default=None, ge=0, le=20)

    @field_validator("away_team_id")
    @classmethod
    def _teams_must_differ(cls, v: int, info) -> int:
        home = info.data.get("home_team_id")
        if home is not None and home == v:
            raise ValueError("home_team_id and away_team_id must differ")
        return v

    @field_validator("status")
    @classmethod
    def _finished_requires_scores(cls, v: MatchStatus, info) -> MatchStatus:
        if v == "finished":
            if info.data.get("home_score") is None or info.data.get("away_score") is None:
                raise ValueError("status='finished' requires home_score and away_score")
        return v


class MatchCreate(MatchBase):
    pass


class MatchUpdate(BaseModel):
    home_score: int | None = Field(default=None, ge=0, le=50)
    away_score: int | None = Field(default=None, ge=0, le=50)
    status: MatchStatus | None = None
    venue: str | None = Field(default=None, max_length=160)
    kickoff_utc: dt.datetime | None = None
    xg_home: float | None = Field(default=None, ge=0, le=20)
    xg_away: float | None = Field(default=None, ge=0, le=20)


class MatchRead(MatchBase):
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime


# --------------------------------------------------------------------------- #
# MatchEvent
# --------------------------------------------------------------------------- #
class MatchEventBase(_OrmModel):
    match_id: int = Field(gt=0)
    team_id: int = Field(gt=0)
    player_id: int | None = Field(default=None, gt=0)
    minute: int = Field(ge=0, le=120)
    extra_seconds: int | None = Field(default=None, ge=0, le=300)
    event_type: EventType
    start_x: float | None = Field(default=None, ge=0, le=100)
    start_y: float | None = Field(default=None, ge=0, le=100)
    end_x: float | None = Field(default=None, ge=0, le=100)
    end_y: float | None = Field(default=None, ge=0, le=100)
    is_successful: bool | None = None
    details: str | None = Field(default=None, max_length=255)


class MatchEventCreate(MatchEventBase):
    pass


class MatchEventRead(MatchEventBase):
    id: int
    created_at: dt.datetime


# --------------------------------------------------------------------------- #
# EloRating
# --------------------------------------------------------------------------- #
class EloRatingBase(_OrmModel):
    team_id: int = Field(gt=0)
    match_id: int | None = Field(default=None, gt=0)
    rating: float
    expected_goal_diff: float | None = None
    as_of_date: dt.date


class EloRatingCreate(EloRatingBase):
    pass


class EloRatingRead(EloRatingBase):
    id: int
    created_at: dt.datetime


# --------------------------------------------------------------------------- #
# Prediction (used by Phase 4 engine + Phase 6 API)
# --------------------------------------------------------------------------- #
class MatchPrediction(_OrmModel):
    """Output of the Elo/Poisson predictive engine for a single fixture."""

    match_id: int | None = None
    home_team_id: int
    away_team_id: int
    home_team_name: str
    away_team_name: str
    prob_home_win: float = Field(ge=0, le=1)
    prob_draw: float = Field(ge=0, le=1)
    prob_away_win: float = Field(ge=0, le=1)
    expected_goals_home: float = Field(ge=0)
    expected_goals_away: float = Field(ge=0)
    most_likely_scoreline: str
    model: str = "elo-poisson"
    generated_at: dt.datetime


# --------------------------------------------------------------------------- #
# Generic helpers
# --------------------------------------------------------------------------- #
class HealthResponse(_OrmModel):
    status: Literal["ok"] = "ok"
    database: Literal["connected", "error"]
    version: str


class MessageResponse(_OrmModel):
    message: str


__all__ = [
    "CompetitionCreate", "CompetitionUpdate", "CompetitionRead",
    "TeamCreate", "TeamUpdate", "TeamRead",
    "PlayerCreate", "PlayerUpdate", "PlayerRead",
    "MatchCreate", "MatchUpdate", "MatchRead",
    "MatchEventCreate", "MatchEventRead",
    "EloRatingCreate", "EloRatingRead",
    "MatchPrediction",
    "HealthResponse", "MessageResponse",
]
