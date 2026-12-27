"""Public boundary for the Paris walking experiment."""

from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Goal = Literal["culture", "tech", "exposition", "danse", "atelier", "concert"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Draft(Strict):
    day: date | None
    timezone: Literal["Europe/Paris"]
    start: time | None
    end: time | None
    return_before: bool = False
    origin: Literal["Châtelet"] | None
    destination: Literal["Châtelet"] | None
    goals: list[Goal] = Field(max_length=3)
    max_eur: int | None = Field(ge=0)
    modes: list[Literal["marche"]] = Field(max_length=1)
    min_minutes: int | None = Field(ge=1)
    preferences: list[str] = Field(max_length=3)

    def complete(self) -> bool:
        return bool(
            self.day
            and self.start
            and self.end
            and self.end > self.start
            and self.origin
            and self.destination
            and self.goals
            and self.modes == ["marche"]
        )
