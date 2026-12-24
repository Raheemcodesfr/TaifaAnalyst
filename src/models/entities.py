"""Taifa Analytics — ORM entity models.

Domain: African football analytics. Core entities:

* ``Competition``  — a league/cup (e.g. Kenyan Premier League, CAF CL)
* ``Team``         — a club registered to a competition
* ``Player``       — a squad member of a team
* ``Match``        — a fixture with final score (if played)
* ``MatchEvent``   — granular in-match events (goals, shots, passes, cards)
* ``EloRating``    — historical Elo snapshot per team per match

All tables are registered against :class:`src.models.database.Base`.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.database import Base


# --------------------------------------------------------------------------- #
# Competition
# --------------------------------------------------------------------------- #
class Competition(Base):
    """A league or cup tournament."""

    __tablename__ = "competitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(String(80))
    confederation: Mapped[str] = mapped_column(
        Enum("CAF", "UEFA", "CONMEBOL", "AFC", "OFC", "CONCACAF", name="confederation_enum"),
        default="CAF",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    teams: Mapped[list["Team"]] = relationship(back_populates="competition")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Competition {self.code} ({self.country})>"


# --------------------------------------------------------------------------- #
# Team
# --------------------------------------------------------------------------- #
class Team(Base):
    """A club competing in a competition."""

    __tablename__ = "teams"
    __table_args__ = (
        UniqueConstraint("name", "competition_id", name="uq_team_name_in_comp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    short_name: Mapped[str | None] = mapped_column(String(16))
    country: Mapped[str] = mapped_column(String(80))
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id"), index=True)
    founded_year: Mapped[int | None] = mapped_column(Integer)
    stadium: Mapped[str | None] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    competition: Mapped["Competition"] = relationship(back_populates="teams")
    players: Mapped[list["Player"]] = relationship(back_populates="team")
    home_matches: Mapped[list["Match"]] = relationship(
        back_populates="home_team", foreign_keys="Match.home_team_id"
    )
    away_matches: Mapped[list["Match"]] = relationship(
        back_populates="away_team", foreign_keys="Match.away_team_id"
    )
    elo_history: Mapped[list["EloRating"]] = relationship(back_populates="team")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Team {self.name}>"


# --------------------------------------------------------------------------- #
# Player
# --------------------------------------------------------------------------- #
class Player(Base):
    """A footballer attached to a team."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(160), index=True)
    nationality: Mapped[str] = mapped_column(String(80))
    position: Mapped[str] = mapped_column(
        Enum("GK", "DF", "MF", "FW", name="position_enum"), index=True
    )
    shirt_number: Mapped[int | None] = mapped_column(Integer)
    birth_date: Mapped[dt.date | None] = mapped_column(Date)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), index=True)
    market_value_eur: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    team: Mapped["Team | None"] = relationship(back_populates="players")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Player {self.full_name} ({self.position})>"


# --------------------------------------------------------------------------- #
# Match
# --------------------------------------------------------------------------- #
class Match(Base):
    """A fixture between two teams. Nullable scores until the game is played."""

    __tablename__ = "matches"
    __table_args__ = (
        Index("ix_match_date_competition", "match_date", "competition_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id"), index=True)
    season: Mapped[str] = mapped_column(String(16), index=True)  # e.g. "2025/26"
    match_date: Mapped[dt.date] = mapped_column(Date, index=True)
    kickoff_utc: Mapped[dt.datetime | None] = mapped_column(DateTime)
    venue: Mapped[str | None] = mapped_column(String(160))
    round_name: Mapped[str | None] = mapped_column(String(64))

    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)

    home_score: Mapped[int | None] = mapped_column(Integer)
    away_score: Mapped[int | None] = mapped_column(Integer)

    status: Mapped[str] = mapped_column(
        Enum("scheduled", "live", "finished", "postponed", "cancelled", name="match_status_enum"),
        default="scheduled",
        index=True,
    )
    is_neutral_venue: Mapped[bool] = mapped_column(Boolean, default=False)
    xg_home: Mapped[float | None] = mapped_column(Float)
    xg_away: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    competition: Mapped["Competition"] = relationship()
    home_team: Mapped["Team"] = relationship(back_populates="home_matches", foreign_keys=[home_team_id])
    away_team: Mapped["Team"] = relationship(back_populates="away_matches", foreign_keys=[away_team_id])
    events: Mapped[list["MatchEvent"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )

    @property
    def is_finished(self) -> bool:
        return self.status == "finished" and self.home_score is not None and self.away_score is not None

    @property
    def total_goals(self) -> int:
        if not self.is_finished:
            return 0
        return int(self.home_score) + int(self.away_score)  # type: ignore[arg-type]

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<Match {self.match_date} {self.home_team_id} v {self.away_team_id} [{self.status}]>"
        )


# --------------------------------------------------------------------------- #
# MatchEvent
# --------------------------------------------------------------------------- #
class MatchEvent(Base):
    """Granular in-match event used for tactical visualizations."""

    __tablename__ = "match_events"
    __table_args__ = (
        Index("ix_event_match_type", "match_id", "event_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    player_id: Mapped[int | None] = mapped_column(ForeignKey("players.id"))
    minute: Mapped[int] = mapped_column(Integer)
    extra_seconds: Mapped[int | None] = mapped_column(Integer)

    event_type: Mapped[str] = mapped_column(
        Enum(
            "goal", "shot", "pass", "key_pass", "carry", "tackle",
            "interception", "foul", "yellow_card", "red_card", "substitution",
            name="event_type_enum",
        ),
        index=True,
    )
    # Pitch coordinates normalised to mplsoccer statsbomb convention (0-100 x, 0-100 y)
    start_x: Mapped[float | None] = mapped_column(Float)
    start_y: Mapped[float | None] = mapped_column(Float)
    end_x: Mapped[float | None] = mapped_column(Float)
    end_y: Mapped[float | None] = mapped_column(Float)
    is_successful: Mapped[bool | None] = mapped_column(Boolean)
    details: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    match: Mapped["Match"] = relationship(back_populates="events")
    team: Mapped["Team"] = relationship()
    player: Mapped["Player | None"] = relationship()

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MatchEvent {self.event_type} m{self.minute} match={self.match_id}>"


# --------------------------------------------------------------------------- #
# EloRating
# --------------------------------------------------------------------------- #
class EloRating(Base):
    """Point-in-time Elo rating snapshot for a team after each rated match."""

    __tablename__ = "elo_ratings"
    __table_args__ = (
        UniqueConstraint("team_id", "match_id", name="uq_elo_team_match"),
        Index("ix_elo_team_date", "team_id", "as_of_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    match_id: Mapped[int | None] = mapped_column(ForeignKey("matches.id"))
    rating: Mapped[float] = mapped_column(Float)
    expected_goal_diff: Mapped[float | None] = mapped_column(Float)
    as_of_date: Mapped[dt.date] = mapped_column(Date, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    team: Mapped["Team"] = relationship(back_populates="elo_history")
    match: Mapped["Match | None"] = relationship()

    def __repr__(self) -> str:  # pragma: no cover
        return f"<EloRating team={self.team_id} {self.rating:.1f} @ {self.as_of_date}>"
